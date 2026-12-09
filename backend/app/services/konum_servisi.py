"""Konum, bölge ve sözlük uç noktalarının iş kuralları.

- Görünürlük depoda tek yerde uygulanır (`KonumDeposu`); servis yalnızca sınırları ve
  girdi kurallarını uygular.
- Harita uç noktaları sonuç sayısını sınırlar; sınıra ulaşılırsa `kirpildi` döner.
- Çok büyük alan istenirse reddedilir (tek istekle binlerce kayıt istenmesin).
"""

import uuid
from typing import Any

from sqlalchemy import Row
from sqlalchemy.orm import Session

from app.core.cografya import mesafe_m
from app.core.metin import tr_normalize
from app.repositories.konum_deposu import KonumDeposu, KonumSuzgeci
from app.repositories.sozluk_deposu import SozlukDeposu
from app.schemas.konum import (
    Bolge,
    KonumDetayi,
    KonumListesi,
    KonumOzeti,
    OzellikDegeri,
    OzellikTanimiYaniti,
    SinirKutusu,
    TesisTuruYaniti,
)
from app.services.hatalar import ServisHatasi

ALAN_EN_FAZLA_SONUC = 500
ALAN_KOSEGEN_SINIRI_M = 50_000
ARAMA_EN_KISA = 2
ARAMA_BENZERLIK_ESIGI = 0.5
BOLGE_EN_FAZLA_SONUC = 10


def _desen(kelime: str) -> str:
    """LIKE deseni: kelimenin içindeki % ve _ işaretleri harf olarak aranır."""
    kacisli = kelime.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{kacisli}%"


def _ozet(satir: Row[Any], mesafe: bool = False) -> KonumOzeti:
    return KonumOzeti(
        id=satir.id,
        ad=satir.ad,
        ibadet_yeri_turu=satir.ibadet_yeri_turu,
        tesis_turu=satir.tesis_turu,
        bina_adi=satir.bina_adi,
        ilce=satir.ilce,
        mahalle=satir.mahalle,
        enlem=satir.enlem,
        boylam=satir.boylam,
        ozellikler=list(satir.ozellikler),
        dogrulandi_mi=satir.dogrulandi_mi,
        mesafe_m=round(satir.mesafe_m, 1) if mesafe else None,
    )


def _liste(satirlar: list[Row[Any]], sinir: int, mesafe: bool = False) -> KonumListesi:
    """Depodan `sinir + 1` satır istenir; fazlası varsa kırpılır ve bayrak kaldırılır."""
    return KonumListesi(
        konumlar=[_ozet(s, mesafe) for s in satirlar[:sinir]], kirpildi=len(satirlar) > sinir
    )


class KonumServisi:
    def __init__(self, oturum: Session) -> None:
        self._konumlar = KonumDeposu(oturum)
        self._sozluk = SozlukDeposu(oturum)

    # --- süzgeç ---

    def suzgec(
        self,
        ibadet_yeri_turu: str | None = None,
        tesis_turu: str | None = None,
        ozellikler: list[str] | None = None,
    ) -> KonumSuzgeci:
        ozellikler = list(dict.fromkeys(ozellikler or []))
        if tesis_turu is not None:
            gecerli = {t.anahtar for t in self._sozluk.tesis_turleri()}
            if tesis_turu not in gecerli:
                raise ServisHatasi("BILINMEYEN_TESIS_TURU", f"Bilinmeyen tesis türü: {tesis_turu}")
        if ozellikler:
            filtrelenebilir = {
                o.anahtar for o in self._sozluk.ozellik_tanimlari() if o.filtrelenebilir_mi
            }
            bilinmeyen = [o for o in ozellikler if o not in filtrelenebilir]
            if bilinmeyen:
                raise ServisHatasi(
                    "BILINMEYEN_OZELLIK",
                    "Bu özelliklere göre süzülemez: " + ", ".join(bilinmeyen),
                )
        return KonumSuzgeci(ibadet_yeri_turu, tesis_turu, tuple(ozellikler))

    # --- konumlar ---

    def yakin(
        self, enlem: float, boylam: float, yaricap_m: float, adet: int, suzgec: KonumSuzgeci
    ) -> KonumListesi:
        satirlar = self._konumlar.yakin(enlem, boylam, yaricap_m, adet + 1, suzgec)
        return _liste(list(satirlar), adet, mesafe=True)

    def alan(
        self, bati: float, guney: float, dogu: float, kuzey: float, suzgec: KonumSuzgeci
    ) -> KonumListesi:
        if bati >= dogu or guney >= kuzey:
            raise ServisHatasi(
                "GECERSIZ_ALAN", "Alan sınırları hatalı: batı < doğu ve güney < kuzey olmalı."
            )
        if mesafe_m(guney, bati, kuzey, dogu) > ALAN_KOSEGEN_SINIRI_M:
            raise ServisHatasi("ALAN_COK_BUYUK", "Görünen alan çok büyük; lütfen yakınlaştırın.")
        satirlar = self._konumlar.alan(bati, guney, dogu, kuzey, ALAN_EN_FAZLA_SONUC + 1, suzgec)
        return _liste(list(satirlar), ALAN_EN_FAZLA_SONUC)

    def ara(self, q: str, adet: int, suzgec: KonumSuzgeci) -> KonumListesi:
        normal = tr_normalize(q)
        kelimeler = [k for k in normal.split(" ") if k]
        if len(normal.replace(" ", "")) < ARAMA_EN_KISA:
            raise ServisHatasi("ARAMA_COK_KISA", f"Arama en az {ARAMA_EN_KISA} harf olmalı.")
        satirlar = self._konumlar.ara(
            normal, [_desen(k) for k in kelimeler], ARAMA_BENZERLIK_ESIGI, adet + 1, suzgec
        )
        return _liste(list(satirlar), adet)

    def detay(self, konum_id: uuid.UUID) -> KonumDetayi:
        satir = self._konumlar.detay(konum_id)
        if satir is None:
            raise ServisHatasi("KONUM_BULUNAMADI", "Konum bulunamadı.")
        ozet = _ozet(satir)
        return KonumDetayi(
            **ozet.model_dump(),
            il=satir.il,
            adres=satir.adres,
            kat=satir.kat,
            tarif=satir.tarif,
            aciklama=satir.aciklama,
            guncellenme_zamani=satir.guncellenme_zamani,
            ozellik_degerleri=[
                OzellikDegeri(
                    anahtar=d.anahtar,
                    etiket=d.etiket,
                    veri_tipi=d.veri_tipi,
                    deger=d.deger,
                    dogrulandi_mi=d.dogrulandi_mi,
                )
                for d in self._konumlar.ozellik_degerleri(konum_id)
            ],
        )

    # --- bölgeler ve sözlükler ---

    def bolge_ara(self, q: str) -> list[Bolge]:
        normal = tr_normalize(q)
        if len(normal.replace(" ", "")) < ARAMA_EN_KISA:
            raise ServisHatasi("ARAMA_COK_KISA", f"Arama en az {ARAMA_EN_KISA} harf olmalı.")
        return [
            Bolge(
                tur=s.tur,
                id=s.kimlik,
                ad=s.ad,
                il=s.il,
                sinir_kutusu=(
                    SinirKutusu(bati=s.bati, guney=s.guney, dogu=s.dogu, kuzey=s.kuzey)
                    if s.bati is not None
                    else None
                ),
            )
            for s in self._sozluk.bolge_ara(normal, BOLGE_EN_FAZLA_SONUC)
        ]

    def tesis_turleri(self) -> list[TesisTuruYaniti]:
        return [
            TesisTuruYaniti(anahtar=t.anahtar, etiket=t.etiket)
            for t in self._sozluk.tesis_turleri()
        ]

    def ozellik_tanimlari(self) -> list[OzellikTanimiYaniti]:
        return [
            OzellikTanimiYaniti(
                anahtar=o.anahtar,
                etiket=o.etiket,
                veri_tipi=o.veri_tipi,
                filtrelenebilir_mi=o.filtrelenebilir_mi,
            )
            for o in self._sozluk.ozellik_tanimlari()
        ]
