"""İstasyon listesinde mescidi olan istasyonları konum olarak içe aktarır.

Akış (her fiziksel istasyon için):
1. Yalnızca mescidi olan ve hizmette olan istasyonlar alınır; diğerleri yalnızca sayılır.
2. Koordinat OSM istasyon noktasından bulunur (`istasyon_kurallari`). Bulunamazsa konum
   oluşturulmaz; ham kayıt ve sorun kaydı tutulur.
3. İlçe ve mahalle noktanın düştüğü OSM sınırından bulunur; il sınırı dışındaysa alınmaz.

Kurallar:
- Tekrar çalışınca çift kayıt oluşmaz (dış kimlik = kaynaktaki fiziksel istasyon kimliği).
- Konumlar `dogrulanmadi` yazılır (haritada görünmez); yayın ayrı adımdır.
- Kilitli alanların ve yayınlanmış koordinatların üzerine yazılmaz; çakışma kaydedilir.
- Kaynakta artık mescidi görünmeyen istasyonun konumu silinmez; işaretlenir ve sorun
  olarak kaydedilir.
"""

import csv
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoalchemy2 import WKTElement
from sqlalchemy.orm import Session

from app.integrations.cami_listesi.normalize import icerik_ozeti
from app.integrations.istasyon_listesi.cozumle import FizikselIstasyon
from app.integrations.temel import DisKaynakHatasi
from app.models import DisKaynakKaydi, Konum, KonumOzellikDegeri
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu
from app.repositories.osm_deposu import OsmDeposu
from app.services.istasyon_kurallari import (
    MARMARAY_HATTI,
    IstasyonKarari,
    istasyon_karari,
    osm_istasyonu,
)

KAYNAK = "istasyon_listesi"
ABDEST_OZELLIGI = "abdesthane"
# Kaynağın yazdığı tarif/açıklama metinleri alınmaz; kat, tarif ve açıklama alanları
# yönetici veya kullanıcı katkısıyla (kendi cümleleriyle) doldurulur.
GUNCELLENEN_ALANLAR = ("ad", "tesis_turu_id", "bina_adi")
DOGRULAMA_ETIKETI = {"yerinde": "Yerinde doğrulandı", "bildirim": "Kullanıcı bildirimi"}

_CSV_BASLIKLARI = [
    "sonuc",
    "guven",
    "istasyon",
    "hatlar",
    "ilce",
    "mahalle",
    "istasyon_dogrulama",
    "abdest",
    "osm_ad",
    "osm_aday_sayisi",
    "enlem",
    "boylam",
    "google_haritalar",
    "osm",
]


def hat_adi(slug: str) -> str:
    return "Marmaray" if slug == MARMARAY_HATTI else slug.upper()


@dataclass
class IstasyonAktarmaRaporu:
    il: str
    kuru_calistirma: bool
    calisma_id: uuid.UUID | None = None
    istasyon: int = 0
    mescitli: int = 0
    osm_istasyonu: int = 0
    sonuc: Counter[str] = field(default_factory=Counter)
    guven: Counter[int] = field(default_factory=Counter)
    csv_dosyasi: Path | None = None

    def yazdir(self) -> None:
        baslik = "KURU ÇALIŞTIRMA (yazılmadı)" if self.kuru_calistirma else "TAMAMLANDI"
        print(f"\n=== İstasyon mescitleri içe aktarma: {baslik} ===")
        print(f"İl                    : {self.il}")
        print(f"Çalışma kimliği       : {self.calisma_id or '-'}")
        print(f"Fiziksel istasyon     : {self.istasyon}")
        print(f"Mescidi olan          : {self.mescitli}")
        print(f"OSM istasyon noktası  : {self.osm_istasyonu}")
        print("Sonuçlar              :")
        for ad, adet in self.sonuc.most_common():
            print(f"  {ad}: {adet}")
        print("Güven dağılımı        :")
        for puan in sorted(self.guven, reverse=True):
            print(f"  {puan}: {self.guven[puan]}")
        if self.csv_dosyasi:
            print(f"Kontrol listesi       : {self.csv_dosyasi}")
        print("Not: Konumlar 'dogrulanmadi' yazıldı; haritada görünmezler.")


class IstasyonAktarmaServisi:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum
        self._depo = IceAktarmaDeposu(oturum)
        self._osm = OsmDeposu(oturum)

    def calistir(
        self,
        istasyonlar: list[FizikselIstasyon],
        osm_ogeleri: list[dict[str, Any]],
        *,
        il: str,
        rapor_klasoru: Path | None = None,
        kuru_calistirma: bool = False,
    ) -> IstasyonAktarmaRaporu:
        rapor = IstasyonAktarmaRaporu(il=il, kuru_calistirma=kuru_calistirma)
        satirlar: list[list[Any]] = []
        try:
            self._isle(rapor, istasyonlar, osm_ogeleri, il, satirlar)
            if rapor_klasoru is not None:
                rapor.csv_dosyasi = self._csv_yaz(rapor_klasoru, satirlar)
        except Exception:
            self._oturum.rollback()
            raise
        if kuru_calistirma:
            self._oturum.rollback()
            rapor.calisma_id = None
        else:
            self._oturum.commit()
        return rapor

    def _isle(
        self,
        rapor: IstasyonAktarmaRaporu,
        istasyonlar: list[FizikselIstasyon],
        osm_ogeleri: list[dict[str, Any]],
        il: str,
        satirlar: list[list[Any]],
    ) -> None:
        il_id = self._depo.il_kimligi(il)
        if il_id is None:
            raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
        ilce_adlari = self._depo.ilce_adlari(il_id)
        tesis = {
            "metro": self._depo.tesis_turu_kimligi("metro_istasyonu"),
            "marmaray": self._depo.tesis_turu_kimligi("marmaray_istasyonu"),
        }
        ozellikler = self._depo.ozellik_kimlikleri()
        if ABDEST_OZELLIGI not in ozellikler:
            raise DisKaynakHatasi(f"Özellik tanımı veritabanında yok: {ABDEST_OZELLIGI}")
        calisma = self._depo.calisma_olustur(
            KAYNAK, {"il": il, "kuru_calistirma": rapor.kuru_calistirma}
        )
        rapor.calisma_id = calisma.id
        osm_listesi = [o for o in map(osm_istasyonu, osm_ogeleri) if o is not None]
        rapor.osm_istasyonu = len(osm_listesi)
        mevcutlar = self._depo.dis_kayitlari(KAYNAK)
        gorulenler: set[str] = set()
        simdi = datetime.now(UTC)

        for ist in istasyonlar:
            rapor.istasyon += 1
            if not ist.mescit_var:
                neden = "acilmamis" if ist.mescit_durumu == "var" else ist.mescit_durumu
                rapor.sonuc[f"alinmadi:{neden}"] += 1
                continue
            rapor.mescitli += 1
            gorulenler.add(ist.kimlik)
            kayit = mevcutlar.get(ist.kimlik)
            karar = istasyon_karari(ist.ad, ist.hatlar, osm_listesi, ist.komsular)
            if isinstance(karar, str):
                self._konumsuz(rapor, calisma.id, ist, kayit, karar, {}, simdi)
                satirlar.append(self._csv_satiri(karar, ist, None, None, None))
                continue
            nokta = self._osm.nokta_konumu(il_id, karar.osm.enlem, karar.osm.boylam)
            if nokta.ilce_id is None:
                ayrinti = {"osm": karar.osm.kimlik}
                self._konumsuz(rapor, calisma.id, ist, kayit, "il_disi", ayrinti, simdi)
                satirlar.append(self._csv_satiri("il_disi", ist, karar, None, None))
                continue

            tesis_id = tesis["metro" if set(ist.hatlar) - {MARMARAY_HATTI} else "marmaray"]
            alanlar = {
                "ad": f"{ist.ad} İstasyonu Mescidi",
                "tesis_turu_id": tesis_id,
                "bina_adi": f"{ist.ad} İstasyonu ({', '.join(map(hat_adi, ist.hatlar))})",
            }
            konum = self._depo.konum(kayit.konum_id) if kayit and kayit.konum_id else None
            if konum is None:
                konum = self._konum_ekle(il_id, nokta.ilce_id, nokta.mahalle_adi, alanlar, karar)
                sonuc = "eklendi"
            else:
                onceki_osm = (kayit.normalize_veri or {}).get("osm") if kayit else None
                koordinat_degisti = (
                    konum.geom is None
                    or not onceki_osm
                    or onceki_osm.get("kimlik") != karar.osm.kimlik
                    or konum.koordinat_guveni != karar.guven
                )
                cakismalar = self._konum_guncelle(
                    konum, nokta.ilce_id, nokta.mahalle_adi, alanlar, karar, koordinat_degisti
                )
                sonuc = "guncellendi" if self._oturum.is_modified(konum) else "degismedi"
                if cakismalar:
                    rapor.sonuc["cakisma"] += 1
                    self._depo.sorun_ekle(
                        calisma.id, "cakisma", {"alanlar": cakismalar}, ist.kimlik
                    )
            self._ozellik_yaz(konum.id, ozellikler[ABDEST_OZELLIGI], ist.abdest)
            self._dis_kayit_yaz(kayit, ist, konum.id, calisma.id, simdi, karar)
            rapor.sonuc[sonuc] += 1
            rapor.guven[karar.guven] += 1
            satirlar.append(
                self._csv_satiri(
                    sonuc, ist, karar, ilce_adlari.get(nokta.ilce_id), nokta.mahalle_adi
                )
            )

        for dis_kimlik, kayit in mevcutlar.items():
            if dis_kimlik in gorulenler or not kayit.kaynakta_var_mi:
                continue
            kayit.kaynakta_var_mi = False
            kayit.son_calisma_id = calisma.id
            rapor.sonuc["artik_mescitli_degil"] += 1
            self._depo.sorun_ekle(
                calisma.id,
                "kaynakta_kayboldu",
                {"ad": (kayit.normalize_veri or {}).get("ad"), "not": "konum silinmedi"},
                dis_kimlik,
            )

        calisma.eklenen = rapor.sonuc["eklendi"]
        calisma.guncellenen = rapor.sonuc["guncellendi"]
        calisma.degismeyen = rapor.sonuc["degismedi"]
        calisma.atlanan = rapor.istasyon - rapor.mescitli
        calisma.hatali = rapor.sonuc["osm_bulunamadi"] + rapor.sonuc["belirsiz"]
        calisma.cakisan = rapor.sonuc["cakisma"]
        calisma.durum = "tamamlandi"
        calisma.bitis = datetime.now(UTC)
        self._oturum.flush()

    def _konumsuz(
        self,
        rapor: IstasyonAktarmaRaporu,
        calisma_id: uuid.UUID,
        ist: FizikselIstasyon,
        kayit: DisKaynakKaydi | None,
        sebep: str,
        ayrinti: dict[str, Any],
        simdi: datetime,
    ) -> None:
        rapor.sonuc[sebep] += 1
        sorun = "dogrulama_hatasi" if sebep == "il_disi" else "koordinat_yok"
        self._depo.sorun_ekle(
            calisma_id,
            sorun,
            {"sebep": sebep, "ad": ist.ad, "hatlar": ist.hatlar, **ayrinti},
            ist.kimlik,
        )
        konum_id = kayit.konum_id if kayit else None
        self._dis_kayit_yaz(kayit, ist, konum_id, calisma_id, simdi, None)

    def _konum_ekle(
        self,
        il_id: int,
        ilce_id: uuid.UUID,
        mahalle: str | None,
        alanlar: dict[str, Any],
        karar: IstasyonKarari,
    ) -> Konum:
        konum = Konum(
            id=uuid.uuid4(),
            ibadet_yeri_turu="mescit",
            il_id=il_id,
            ilce_id=ilce_id,
            mahalle=mahalle,
            kaynak=KAYNAK,
            dogrulama_durumu="dogrulanmadi",
            **alanlar,
        )
        self._koordinat_yaz(konum, karar)
        self._depo.ekle(konum)
        self._oturum.flush()
        return konum

    def _konum_guncelle(
        self,
        konum: Konum,
        ilce_id: uuid.UUID,
        mahalle: str | None,
        alanlar: dict[str, Any],
        karar: IstasyonKarari,
        koordinat_degisti: bool,
    ) -> list[dict[str, str]]:
        cakismalar: list[dict[str, str]] = []
        for alan in GUNCELLENEN_ALANLAR:
            mevcut, gelen = getattr(konum, alan), alanlar[alan]
            if mevcut == gelen:
                continue
            if alan in konum.kilitli_alanlar:
                cakismalar.append({"alan": alan, "mevcut": str(mevcut), "kaynaktaki": str(gelen)})
            else:
                setattr(konum, alan, gelen)
        otomatik = konum.koordinat_yontemi in (None, "osm_eslesme")
        if (
            koordinat_degisti
            and "geom" not in konum.kilitli_alanlar
            and otomatik
            and konum.koordinat_durumu != "dogrulandi"
        ):
            self._koordinat_yaz(konum, karar)
            konum.ilce_id = ilce_id
            konum.mahalle = mahalle
        return cakismalar

    @staticmethod
    def _koordinat_yaz(konum: Konum, karar: IstasyonKarari) -> None:
        konum.geom = WKTElement(f"POINT({karar.osm.boylam} {karar.osm.enlem})", srid=4326)
        konum.koordinat_durumu = "dogrulanmadi"
        konum.koordinat_yontemi = "osm_eslesme"
        konum.koordinat_guveni = karar.guven

    def _ozellik_yaz(self, konum_id: uuid.UUID, ozellik_id: int, deger: bool | None) -> None:
        if deger is None:
            return
        satir = self._depo.ozellik_degerleri(konum_id).get(ozellik_id)
        if satir is None:
            self._depo.ekle(
                KonumOzellikDegeri(
                    konum_id=konum_id, ozellik_tanimi_id=ozellik_id, deger=deger, kaynak=KAYNAK
                )
            )
        elif satir.deger != deger and satir.kaynak == KAYNAK and not satir.dogrulandi_mi:
            satir.deger = deger

    def _dis_kayit_yaz(
        self,
        kayit: DisKaynakKaydi | None,
        ist: FizikselIstasyon,
        konum_id: uuid.UUID | None,
        calisma_id: uuid.UUID,
        simdi: datetime,
        karar: IstasyonKarari | None,
    ) -> None:
        ham = ist.sozluk()
        normalize = {
            **ham,
            "osm": None
            if karar is None
            else {
                "kimlik": karar.osm.kimlik,
                "ad": karar.osm.ad,
                "eslesme": karar.eslesme,
                "aday_sayisi": karar.aday_sayisi,
                "yayilim_m": karar.yayilim_m,
            },
        }
        if kayit is None:
            self._depo.ekle(
                DisKaynakKaydi(
                    kaynak=KAYNAK,
                    dis_kimlik=ist.kimlik,
                    konum_id=konum_id,
                    ham_veri=ham,
                    normalize_veri=normalize,
                    icerik_ozeti=icerik_ozeti(ham),
                    ilk_gorulme=simdi,
                    son_gorulme=simdi,
                    son_calisma_id=calisma_id,
                )
            )
            return
        kayit.konum_id = konum_id
        if kayit.ham_veri != ham:
            kayit.ham_veri = ham
            kayit.icerik_ozeti = icerik_ozeti(ham)
        if kayit.normalize_veri != normalize:
            kayit.normalize_veri = normalize
        kayit.son_gorulme = simdi
        kayit.kaynakta_var_mi = True
        kayit.son_calisma_id = calisma_id

    @staticmethod
    def _csv_satiri(
        sonuc: str,
        ist: FizikselIstasyon,
        karar: IstasyonKarari | None,
        ilce: str | None,
        mahalle: str | None,
    ) -> list[Any]:
        osm = karar.osm if karar else None
        return [
            sonuc,
            karar.guven if karar else "",
            ist.ad,
            ", ".join(map(hat_adi, ist.hatlar)),
            ilce or "",
            mahalle or "",
            DOGRULAMA_ETIKETI.get(ist.dogrulama_kaynagi or "", ist.dogrulama_kaynagi or ""),
            {True: "var", False: "yok", None: "bilinmiyor"}[ist.abdest],
            osm.ad if osm else "",
            karar.aday_sayisi if karar else "",
            f"{osm.enlem:.6f}" if osm else "",
            f"{osm.boylam:.6f}" if osm else "",
            f"https://www.google.com/maps?q={osm.enlem:.6f},{osm.boylam:.6f}" if osm else "",
            f"https://www.openstreetmap.org/{osm.kimlik}" if osm else "",
        ]

    @staticmethod
    def _csv_yaz(klasor: Path, satirlar: list[list[Any]]) -> Path:
        klasor.mkdir(parents=True, exist_ok=True)
        zaman = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        yol = klasor / f"istasyon_{zaman}.csv"
        with yol.open("w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow(_CSV_BASLIKLARI)
            for satir in sorted(satirlar, key=lambda s: (str(s[0]), str(s[2]))):
                yazici.writerow(satir)
        return yol
