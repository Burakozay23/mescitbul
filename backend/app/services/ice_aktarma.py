"""Cami listesi kayıtlarını veritabanına aktaran servis.

Kurallar:
- Aynı betik tekrar çalışınca çift kayıt oluşmaz (kalıcı dış kimlik ile eşleşir).
- Kullanıcı/yönetici tarafından düzeltilmiş (kilitli) alanların üzerine yazılmaz; çakışma olarak
  kaydedilir. Kullanıcının doğruladığı özellik değerleri de korunur.
- Geçersiz kayıt sessizce atılmaz; `senkronizasyon_sorunlari` tablosuna sebebiyle yazılır.
- Kaynaktan kaybolan kayıt silinmez; işaretlenir ve sorun olarak kaydedilir.
- İçe aktarılan konumlar koordinatsızdır (`koordinat_durumu = yok`) ve doğrulanmamıştır; bu
  yüzden herkese açık sorgulara (HERKESE_ACIK_KOSUL) girmez.
"""

import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.metin import tr_normalize
from app.integrations.cami_listesi.normalize import icerik_ozeti, normalize_et
from app.integrations.temel import DisKaynakHatasi, DogrulamaHatasi, NormalizeKayit
from app.models import DisKaynakKaydi, Konum, KonumOzellikDegeri
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu

KAYNAK = "cami_listesi"
TESIS_TURU = {"cami": "bagimsiz_cami", "mescit": "diger"}
# Kaynağın güncelleyebileceği konum alanları (kilitli değillerse)
GUNCELLENEN_ALANLAR = ("ad", "ibadet_yeri_turu", "mahalle", "adres", "ilce_id")


@dataclass
class IceAktarmaRaporu:
    calisma_id: uuid.UUID | None
    il: str
    ilce: str | None
    kuru_calistirma: bool
    okunan: int = 0
    eklenen: int = 0
    guncellenen: int = 0
    degismeyen: int = 0
    atlanan: int = 0
    hatali: int = 0
    cakisan: int = 0
    kaybolan: int = 0
    sorunlar: Counter[str] = field(default_factory=Counter)
    tur_dagilimi: Counter[str] = field(default_factory=Counter)


class CamiListesiIceAktarmaServisi:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum
        self._depo = IceAktarmaDeposu(oturum)
        # Modellerde ilişki (relationship) tanımlı olmadığı için yazma sırası elle verilir:
        # önce yeni konumlar, sonra onlara bağlı ham kayıtlar ve özellik değerleri.
        self._yeni_konumlar: list[Konum] = []
        self._yeni_bagimlilar: list[object] = []

    def calistir(
        self,
        ham_kayitlar: Iterable[dict[str, Any]],
        *,
        il: str,
        ilce: str | None = None,
        beklenen_toplam: int | None = None,
        parametreler: dict[str, Any] | None = None,
        kuru_calistirma: bool = False,
    ) -> IceAktarmaRaporu:
        """Tek bir işlem (transaction) içinde çalışır. Kuru çalıştırmada her şey geri alınır.

        Hata olursa değişiklikler geri alınır ve çalışma 'basarisiz' olarak kaydedilir
        (kuru çalıştırma değilse); hata yeniden fırlatılır.
        """
        rapor = IceAktarmaRaporu(calisma_id=None, il=il, ilce=ilce, kuru_calistirma=kuru_calistirma)
        tum_parametreler = {
            "il": il,
            "ilce": ilce,
            "kuru_calistirma": kuru_calistirma,
            **(parametreler or {}),
        }
        try:
            self._isle(rapor, ham_kayitlar, il, ilce, beklenen_toplam, tum_parametreler)
        except Exception as hata:
            self._oturum.rollback()
            if not kuru_calistirma:
                self._basarisiz_kaydet(tum_parametreler, hata)
            raise
        if kuru_calistirma:
            self._oturum.rollback()
            rapor.calisma_id = None
        else:
            self._oturum.commit()
        return rapor

    def _isle(
        self,
        rapor: IceAktarmaRaporu,
        ham_kayitlar: Iterable[dict[str, Any]],
        il: str,
        ilce: str | None,
        beklenen_toplam: int | None,
        parametreler: dict[str, Any],
    ) -> None:
        il_id = self._depo.il_kimligi(il)
        if il_id is None:
            raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
        ilceler = self._depo.ilce_haritasi(il_id)
        tesis_turleri = {
            tur: self._depo.tesis_turu_kimligi(anahtar) for tur, anahtar in TESIS_TURU.items()
        }
        ozellikler = self._depo.ozellik_kimlikleri()
        calisma = self._depo.calisma_olustur(KAYNAK, parametreler)
        rapor.calisma_id = calisma.id
        simdi = datetime.now(UTC)
        mevcutlar = self._depo.dis_kayitlari(KAYNAK)
        gorulenler: set[str] = set()

        for ham in ham_kayitlar:
            rapor.okunan += 1
            sonuc = normalize_et(ham)
            if isinstance(sonuc, DogrulamaHatasi):
                self._dogrulama_hatasi(
                    rapor, calisma.id, sonuc.sebep, sonuc.ayrinti, ham, sonuc.dis_kimlik
                )
                continue
            if tr_normalize(sonuc.il_adi) != tr_normalize(il):
                self._dogrulama_hatasi(
                    rapor, calisma.id, "beklenmeyen_il", {"il": sonuc.il_adi}, ham, sonuc.dis_kimlik
                )
                continue
            ilce_id = ilceler.get(tr_normalize(sonuc.ilce_adi))
            if ilce_id is None:
                self._dogrulama_hatasi(
                    rapor,
                    calisma.id,
                    "bilinmeyen_ilce",
                    {"ilce": sonuc.ilce_adi},
                    ham,
                    sonuc.dis_kimlik,
                )
                continue
            if sonuc.dis_kimlik in gorulenler:
                rapor.atlanan += 1
                rapor.sorunlar["olasi_cift"] += 1
                self._depo.sorun_ekle(
                    calisma.id,
                    "olasi_cift",
                    {"ad": sonuc.ad_ham, "ilce": sonuc.ilce_adi},
                    sonuc.dis_kimlik,
                )
                continue
            gorulenler.add(sonuc.dis_kimlik)
            rapor.tur_dagilimi[sonuc.ibadet_yeri_turu] += 1

            ozet = icerik_ozeti(ham)
            kayit = mevcutlar.get(sonuc.dis_kimlik)
            if kayit is None:
                self._yeni_ekle(
                    sonuc, ham, ozet, il_id, ilce_id, tesis_turleri, ozellikler, calisma.id, simdi
                )
                rapor.eklenen += 1
            elif kayit.konum_id is None:
                rapor.cakisan += 1
                rapor.sorunlar["cakisma"] += 1
                self._depo.sorun_ekle(
                    calisma.id, "cakisma", {"sebep": "konum_silinmis"}, sonuc.dis_kimlik
                )
                self._goruldu_isaretle(kayit, calisma.id, simdi)
            elif kayit.icerik_ozeti == ozet and kayit.normalize_veri == sonuc.sozluk():
                # Ne kaynak ne de normalleştirme kuralları değişti
                self._goruldu_isaretle(kayit, calisma.id, simdi)
                rapor.degismeyen += 1
            else:
                cakismalar = self._guncelle(
                    kayit, sonuc, ham, ozet, ilce_id, ozellikler, calisma.id, simdi
                )
                rapor.guncellenen += 1
                if cakismalar:
                    rapor.cakisan += 1
                    rapor.sorunlar["cakisma"] += 1
                    self._depo.sorun_ekle(
                        calisma.id, "cakisma", {"alanlar": cakismalar}, sonuc.dis_kimlik
                    )

        for konum in self._yeni_konumlar:
            self._depo.ekle(konum)
        self._oturum.flush()
        for nesne in self._yeni_bagimlilar:
            self._depo.ekle(nesne)
        self._oturum.flush()
        self._yeni_konumlar.clear()
        self._yeni_bagimlilar.clear()

        tam_okuma = ilce is None and (beklenen_toplam is None or rapor.okunan == beklenen_toplam)
        if beklenen_toplam is not None and rapor.okunan != beklenen_toplam:
            raise DisKaynakHatasi(
                f"Okunan kayıt sayısı ({rapor.okunan}) beklenenle ({beklenen_toplam}) uyuşmuyor."
            )
        if tam_okuma:
            self._kaybolanlari_isaretle(rapor, mevcutlar, gorulenler, il, calisma.id)

        calisma.eklenen = rapor.eklenen
        calisma.guncellenen = rapor.guncellenen
        calisma.degismeyen = rapor.degismeyen
        calisma.atlanan = rapor.atlanan
        calisma.hatali = rapor.hatali
        calisma.cakisan = rapor.cakisan
        calisma.durum = "tamamlandi"
        calisma.bitis = datetime.now(UTC)
        self._oturum.flush()

    def _dogrulama_hatasi(
        self,
        rapor: IceAktarmaRaporu,
        calisma_id: uuid.UUID,
        sebep: str,
        ayrinti: dict[str, Any],
        ham: dict[str, Any],
        dis_kimlik: str | None,
    ) -> None:
        rapor.hatali += 1
        rapor.sorunlar[f"dogrulama_hatasi:{sebep}"] += 1
        self._depo.sorun_ekle(
            calisma_id, "dogrulama_hatasi", {"sebep": sebep, **ayrinti, "ham": ham}, dis_kimlik
        )

    def _yeni_ekle(
        self,
        kayit: NormalizeKayit,
        ham: dict[str, Any],
        ozet: str,
        il_id: int,
        ilce_id: uuid.UUID,
        tesis_turleri: dict[str, int],
        ozellikler: dict[str, int],
        calisma_id: uuid.UUID,
        simdi: datetime,
    ) -> None:
        konum = Konum(
            id=uuid.uuid4(),
            ad=kayit.ad,
            ibadet_yeri_turu=kayit.ibadet_yeri_turu,
            tesis_turu_id=tesis_turleri[kayit.ibadet_yeri_turu],
            il_id=il_id,
            ilce_id=ilce_id,
            mahalle=kayit.mahalle,
            adres=kayit.adres,
            kaynak=KAYNAK,
            koordinat_durumu="yok",
            dogrulama_durumu="dogrulanmadi",
        )
        self._yeni_konumlar.append(konum)
        self._yeni_bagimlilar.append(
            DisKaynakKaydi(
                kaynak=KAYNAK,
                dis_kimlik=kayit.dis_kimlik,
                konum_id=konum.id,
                ham_veri=ham,
                normalize_veri=kayit.sozluk(),
                icerik_ozeti=ozet,
                ilk_gorulme=simdi,
                son_gorulme=simdi,
                son_calisma_id=calisma_id,
            )
        )
        for anahtar, deger in kayit.ozellikler.items():
            self._yeni_bagimlilar.append(
                KonumOzellikDegeri(
                    konum_id=konum.id,
                    ozellik_tanimi_id=self._ozellik_kimligi(ozellikler, anahtar),
                    deger=deger,
                    kaynak=KAYNAK,
                )
            )

    def _guncelle(
        self,
        kayit: DisKaynakKaydi,
        yeni: NormalizeKayit,
        ham: dict[str, Any],
        ozet: str,
        ilce_id: uuid.UUID,
        ozellikler: dict[str, int],
        calisma_id: uuid.UUID,
        simdi: datetime,
    ) -> list[dict[str, Any]]:
        """Değişen alanları günceller; kilitli/kullanıcıya ait alanları çakışma olarak döndürür."""
        cakismalar: list[dict[str, Any]] = []
        konum = self._depo.konum(kayit.konum_id) if kayit.konum_id else None
        if konum is None:
            raise DisKaynakHatasi(f"Konum bulunamadı: {kayit.konum_id}")

        yeni_degerler: dict[str, Any] = {
            "ad": yeni.ad,
            "ibadet_yeri_turu": yeni.ibadet_yeri_turu,
            "mahalle": yeni.mahalle,
            "adres": yeni.adres,
            "ilce_id": ilce_id,
        }
        for alan in GUNCELLENEN_ALANLAR:
            mevcut, gelen = getattr(konum, alan), yeni_degerler[alan]
            if mevcut == gelen:
                continue
            if alan in konum.kilitli_alanlar:
                cakismalar.append({"alan": alan, "mevcut": str(mevcut), "kaynaktaki": str(gelen)})
            else:
                setattr(konum, alan, gelen)

        mevcut_ozellikler = self._depo.ozellik_degerleri(konum.id)
        for anahtar, deger in yeni.ozellikler.items():
            ozellik_id = self._ozellik_kimligi(ozellikler, anahtar)
            satir = mevcut_ozellikler.get(ozellik_id)
            if satir is None:
                self._depo.ekle(
                    KonumOzellikDegeri(
                        konum_id=konum.id, ozellik_tanimi_id=ozellik_id, deger=deger, kaynak=KAYNAK
                    )
                )
            elif satir.deger != deger:
                if satir.kaynak == KAYNAK and not satir.dogrulandi_mi:
                    satir.deger = deger
                else:
                    cakismalar.append(
                        {"alan": f"ozellik:{anahtar}", "mevcut": satir.deger, "kaynaktaki": deger}
                    )

        kayit.ham_veri = ham
        kayit.normalize_veri = yeni.sozluk()
        kayit.icerik_ozeti = ozet
        self._goruldu_isaretle(kayit, calisma_id, simdi)
        return cakismalar

    @staticmethod
    def _goruldu_isaretle(kayit: DisKaynakKaydi, calisma_id: uuid.UUID, simdi: datetime) -> None:
        kayit.son_gorulme = simdi
        kayit.kaynakta_var_mi = True
        kayit.son_calisma_id = calisma_id

    def _kaybolanlari_isaretle(
        self,
        rapor: IceAktarmaRaporu,
        mevcutlar: dict[str, DisKaynakKaydi],
        gorulenler: set[str],
        il: str,
        calisma_id: uuid.UUID,
    ) -> None:
        il_norm = tr_normalize(il)
        for dis_kimlik, kayit in mevcutlar.items():
            if dis_kimlik in gorulenler or not kayit.kaynakta_var_mi:
                continue
            kayit_il = (kayit.normalize_veri or {}).get("il_adi", "")
            if tr_normalize(str(kayit_il)) != il_norm:
                continue
            kayit.kaynakta_var_mi = False
            kayit.son_calisma_id = calisma_id
            rapor.kaybolan += 1
            rapor.sorunlar["kaynakta_kayboldu"] += 1
            self._depo.sorun_ekle(
                calisma_id,
                "kaynakta_kayboldu",
                {"ad": (kayit.normalize_veri or {}).get("ad_ham")},
                dis_kimlik,
            )

    @staticmethod
    def _ozellik_kimligi(ozellikler: dict[str, int], anahtar: str) -> int:
        if anahtar not in ozellikler:
            raise DisKaynakHatasi(f"Özellik tanımı veritabanında yok: {anahtar}")
        return ozellikler[anahtar]

    def _basarisiz_kaydet(self, parametreler: dict[str, Any], hata: Exception) -> None:
        calisma = self._depo.calisma_olustur(
            KAYNAK, {**parametreler, "hata": f"{type(hata).__name__}: {hata}"}
        )
        calisma.durum = "basarisiz"
        calisma.bitis = datetime.now(UTC)
        self._oturum.commit()
