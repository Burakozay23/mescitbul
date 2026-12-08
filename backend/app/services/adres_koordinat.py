"""2C: koordinatı bulunamayan konumlar için adres → koordinat → yakındaki OSM camisi.

Akış (her konum için):
1. Diyanet adresi parçalanır (mahalle, yol, kapı no).
2. Kendi Nominatim'imizde yapılandırılmış arama: önce OSM yazımı ("Kemal Sokağı"),
   sonuç yoksa Diyanet yazımı ("Kemal Sokak").
3. Sonucun ilçesi konumun ilçesiyle aynı değilse reddedilir (aynı adlı sokak başka ilçede).
4. Noktanın yakınındaki, henüz eşleşmemiş OSM camileri aranır; karar `adres_kurallari`nda.

Koordinatlar 'dogrulanmadi' yazılır (haritada görünmez); yayın ayrı adımdır.
Ön koşul: 2B (`scripts.koordinat_eslestir`) önce çalışmış olmalı; 2B yeniden çalıştırılırsa
2C de yeniden çalıştırılmalıdır.
"""

import csv
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from geoalchemy2 import WKTElement
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.metin import tr_normalize
from app.integrations.diyanet.adres import adres_parcala
from app.integrations.osm.nominatim import GeokodSonucu
from app.integrations.temel import DisKaynakHatasi
from app.models import DisKaynakKaydi, Konum
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu
from app.repositories.osm_deposu import OsmDeposu
from app.services.adres_kurallari import ARAMA_YARICAPI_M, AdresKarari, YakinCami, adres_karari
from app.services.eslestirme_kurallari import mahalle_uyumlu, yer_kelimeleri

_CSV_BASLIKLARI = [
    "guven",
    "yontem",
    "ilce",
    "diyanet_ad",
    "diyanet_adres",
    "osm_ad",
    "bulunan_yol",
    "bulunan_mahalle",
    "mahalle_uyumlu",
    "cami_ad_benzerligi",
    "camiye_mesafe_m",
    "enlem",
    "boylam",
    "google_haritalar",
    "osm",
]


class Geokodlayici(Protocol):
    def yapili_ara(self, sokak: str, ilce: str, il: str) -> GeokodSonucu | None: ...


@dataclass
class AdresRaporu:
    il: str
    kuru_calistirma: bool
    aday: int = 0
    sonuc: Counter[str] = field(default_factory=Counter)
    guven: Counter[int] = field(default_factory=Counter)
    yazim: Counter[str] = field(default_factory=Counter)
    csv_dosyasi: Path | None = None

    def yazdir(self) -> None:
        baslik = "KURU ÇALIŞTIRMA (yazılmadı)" if self.kuru_calistirma else "TAMAMLANDI"
        print(f"\n=== Adres ile koordinat (2C): {baslik} ===")
        print(f"İl                 : {self.il}")
        print(f"İşlenen konum      : {self.aday}")
        print("Sonuçlar           :")
        for ad, adet in self.sonuc.most_common():
            print(f"  {ad}: {adet}")
        print(f"Bulunan yazım      : {dict(self.yazim)}")
        print("Güven dağılımı     :")
        for puan in sorted(self.guven, reverse=True):
            print(f"  {puan}: {self.guven[puan]}")
        if self.csv_dosyasi:
            print(f"Kontrol listesi    : {self.csv_dosyasi}")
        print("Not: Koordinatlar 'dogrulanmadi' olarak yazıldı; haritada görünmezler.")


class AdresKoordinatServisi:
    def __init__(self, oturum: Session, geokodlayici: Geokodlayici) -> None:
        self._oturum = oturum
        self._geokod = geokodlayici
        self._depo = IceAktarmaDeposu(oturum)
        self._osm = OsmDeposu(oturum)

    def calistir(
        self, *, il: str, rapor_klasoru: Path | None = None, kuru_calistirma: bool = False
    ) -> AdresRaporu:
        rapor = AdresRaporu(il=il, kuru_calistirma=kuru_calistirma)
        satirlar_csv: list[list[Any]] = []
        try:
            il_id = self._depo.il_kimligi(il)
            if il_id is None:
                raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
            adaylar = self._osm.adres_adaylari(il_id)
            rapor.aday = len(adaylar)
            self._onceki_sonuclari_sifirla({a.konum_id for a in adaylar})

            kullanilan_osm: set[str] = set()
            for aday in adaylar:
                sonuc, karar, geokod = self._isle(aday, il, il_id, kullanilan_osm, rapor)
                rapor.sonuc[sonuc] += 1
                if karar is None:
                    continue
                rapor.guven[karar.guven] += 1
                self._yaz(aday.konum_id, karar, geokod)
                if karar.osm_kimligi:
                    kullanilan_osm.add(karar.osm_kimligi)
                satirlar_csv.append(self._csv_satiri(aday, karar, geokod))
            if rapor_klasoru is not None:
                rapor.csv_dosyasi = self._csv_yaz(rapor_klasoru, satirlar_csv)
            self._oturum.flush()
        except Exception:
            self._oturum.rollback()
            raise
        if kuru_calistirma:
            self._oturum.rollback()
        else:
            self._oturum.commit()
        return rapor

    def _isle(
        self,
        aday: Any,
        il: str,
        il_id: int,
        kullanilan_osm: set[str],
        rapor: AdresRaporu,
    ) -> tuple[str, AdresKarari | None, GeokodSonucu | None]:
        if not aday.adres:
            return "adres_yok", None, None
        parca = adres_parcala(aday.adres, aday.ilce_adi)
        if not parca.yol:
            return "yol_ayristirilamadi", None, None

        geokod: GeokodSonucu | None = None
        denenen: set[str] = set()
        for yazim, yol in (("osm", parca.yol_osm_yazimi), ("diyanet", parca.yol)):
            if not yol or yol in denenen:
                continue
            denenen.add(yol)
            sokak = f"{parca.kapi_no} {yol}" if parca.kapi_no else yol
            geokod = self._geokod.yapili_ara(sokak, aday.ilce_adi, il)
            if geokod is not None:
                rapor.yazim[yazim] += 1
                break
        if geokod is None:
            return "adres_bulunamadi", None, None
        if tr_normalize(geokod.ilce or "") != tr_normalize(aday.ilce_adi):
            return "ilce_uyusmadi", None, geokod
        hassasiyet = geokod.hassasiyet
        if hassasiyet is None:
            return "cok_kaba_sonuc", None, geokod

        yakinlar = [
            YakinCami(s.dis_kimlik, s.ad, s.enlem, s.boylam, s.mesafe_m)
            for s in self._osm.yakin_osm_camileri(
                il_id, geokod.enlem, geokod.boylam, ARAMA_YARICAPI_M[hassasiyet]
            )
            if s.dis_kimlik not in kullanilan_osm
        ]
        yer_adlari = yer_kelimeleri(aday.mahalle, parca.mahalle, aday.ilce_adi, geokod.mahalle)
        karar = adres_karari(aday.ad, hassasiyet, geokod.enlem, geokod.boylam, yakinlar, yer_adlari)
        if karar is None:
            return "belirsiz", None, geokod
        etiket = "osm_camisi_bulundu" if karar.yontem == "osm_eslesme" else "yalnizca_adres"
        return f"{etiket}:{hassasiyet}", karar, geokod

    def _onceki_sonuclari_sifirla(self, konum_kimlikleri: set[uuid.UUID]) -> None:
        for konum in self._oturum.scalars(
            select(Konum).where(Konum.id.in_(konum_kimlikleri), Konum.geom.is_not(None))
        ):
            konum.geom = None
            konum.koordinat_durumu = "yok"
            konum.koordinat_yontemi = None
            konum.koordinat_guveni = None
        for kayit in self._oturum.scalars(
            select(DisKaynakKaydi).where(
                DisKaynakKaydi.kaynak == "osm", DisKaynakKaydi.konum_id.in_(konum_kimlikleri)
            )
        ):
            kayit.konum_id = None
            kayit.normalize_veri = {
                k: v for k, v in (kayit.normalize_veri or {}).items() if k != "eslesme"
            }
        self._oturum.flush()

    def _yaz(self, konum_id: uuid.UUID, karar: AdresKarari, geokod: GeokodSonucu | None) -> None:
        konum = self._oturum.get(Konum, konum_id)
        if konum is None:
            raise DisKaynakHatasi(f"Konum bulunamadı: {konum_id}")
        konum.geom = WKTElement(f"POINT({karar.boylam} {karar.enlem})", srid=4326)
        konum.koordinat_durumu = "dogrulanmadi"
        konum.koordinat_yontemi = karar.yontem
        konum.koordinat_guveni = karar.guven
        if karar.osm_kimligi:
            kayit = self._oturum.scalars(
                select(DisKaynakKaydi).where(
                    DisKaynakKaydi.kaynak == "osm", DisKaynakKaydi.dis_kimlik == karar.osm_kimligi
                )
            ).one()
            kayit.konum_id = konum.id
            kayit.normalize_veri = {
                **(kayit.normalize_veri or {}),
                "eslesme": {
                    "asama": "adres",
                    "benzerlik": round(karar.benzerlik or 0.0, 3),
                    "mesafe_m": round(karar.mesafe_m or 0.0, 1),
                    "geokod_rank": geokod.place_rank if geokod else None,
                    "guven": karar.guven,
                    "zaman": datetime.now(UTC).isoformat(),
                },
            }

    @staticmethod
    def _csv_satiri(aday: Any, karar: AdresKarari, geokod: GeokodSonucu | None) -> list[Any]:
        return [
            karar.guven,
            karar.yontem,
            aday.ilce_adi,
            aday.ad,
            aday.adres or "",
            karar.osm_adi or "",
            geokod.yol if geokod else "",
            geokod.mahalle if geokod else "",
            "evet" if geokod and mahalle_uyumlu(aday.mahalle, geokod.mahalle) else "hayir",
            "" if karar.benzerlik is None else f"{karar.benzerlik:.2f}",
            "" if karar.mesafe_m is None else f"{karar.mesafe_m:.0f}",
            f"{karar.enlem:.6f}",
            f"{karar.boylam:.6f}",
            f"https://www.google.com/maps?q={karar.enlem:.6f},{karar.boylam:.6f}",
            f"https://www.openstreetmap.org/{karar.osm_kimligi}" if karar.osm_kimligi else "",
        ]

    @staticmethod
    def _csv_yaz(klasor: Path, satirlar: list[list[Any]]) -> Path:
        klasor.mkdir(parents=True, exist_ok=True)
        zaman = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        yol = klasor / f"adres_koordinat_{zaman}.csv"
        with yol.open("w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow(_CSV_BASLIKLARI)
            for satir in sorted(satirlar, key=lambda s: (-int(s[0]), str(s[3]))):
                yazici.writerow(satir)
        return yol
