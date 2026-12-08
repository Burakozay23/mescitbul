"""Otomatik bulunan koordinatları onaylanan eşiğe göre haritada görünür yapan servis.

Bu bir yönetici kararıdır: her çalıştırma silinemeyen denetim kaydına yazılır ve
`geri_al` ile tersine çevrilebilir.

Görünürlük kuralı (HERKESE_ACIK_KOSUL) iki şey ister:
- dogrulama_durumu = dogrulandi  → caminin var olduğu doğrulanmış (Diyanet resmi kaynak;
  MetroMescit istasyon mescitleri kullanıcı onayıyla)
- koordinat_durumu = dogrulandi  → koordinat güvenilir (güven ≥ eşik)
"""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.integrations.temel import DisKaynakHatasi
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu
from app.repositories.konum_yayin_deposu import KonumYayinDeposu


@dataclass
class YayinRaporu:
    il: str
    esik: int | None
    kuru_calistirma: bool
    geri_alma: bool
    dogrulanan_kayit: int = 0
    dogrulanan_metromescit: int = 0
    yayinlanan_koordinat: int = 0
    geri_alinan: int = 0
    herkese_acik_onceki: int = 0
    herkese_acik_sonraki: int = 0

    def yazdir(self) -> None:
        baslik = "KURU ÇALIŞTIRMA (yazılmadı)" if self.kuru_calistirma else "TAMAMLANDI"
        print(f"\n=== Koordinat yayınlama: {baslik} ===")
        print(f"İl                          : {self.il}")
        if self.geri_alma:
            print(f"Yayından kaldırılan         : {self.geri_alinan}")
        else:
            print(f"Eşik (güven ≥)              : {self.esik}")
            print(f"Doğrulanan Diyanet kaydı    : {self.dogrulanan_kayit}")
            print(f"Doğrulanan MetroMescit kaydı: {self.dogrulanan_metromescit}")
            print(f"Yayınlanan koordinat        : {self.yayinlanan_koordinat}")
        print(
            "Haritada görünen (önce→sonra): "
            f"{self.herkese_acik_onceki} → {self.herkese_acik_sonraki}"
        )


class KoordinatYayinlamaServisi:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum
        self._depo = IceAktarmaDeposu(oturum)
        self._yayin = KonumYayinDeposu(oturum)

    def yayinla(
        self,
        *,
        il: str,
        esik: int,
        diyanet_kayitlarini_dogrula: bool,
        metromescit_kayitlarini_dogrula: bool = False,
        kuru_calistirma: bool = False,
    ) -> YayinRaporu:
        if not 0 <= esik <= 100:
            raise ValueError("Eşik 0 ile 100 arasında olmalı")
        rapor = YayinRaporu(il=il, esik=esik, kuru_calistirma=kuru_calistirma, geri_alma=False)
        il_id = self._il_kimligi(il)
        rapor.herkese_acik_onceki = self._yayin.herkese_acik_sayisi(il_id)
        if diyanet_kayitlarini_dogrula:
            rapor.dogrulanan_kayit = self._yayin.diyanet_kayitlarini_dogrula(il_id)
        if metromescit_kayitlarini_dogrula:
            rapor.dogrulanan_metromescit = self._yayin.kaynak_kayitlarini_dogrula(
                il_id, "metromescit"
            )
        rapor.yayinlanan_koordinat = self._yayin.osm_koordinatlarini_yayinla(il_id, esik)
        rapor.herkese_acik_sonraki = self._yayin.herkese_acik_sayisi(il_id)
        self._yayin.denetim_kaydet(
            "koordinat_toplu_yayinla",
            il_id,
            {
                "esik": esik,
                "diyanet_kayitlari_dogrulandi": diyanet_kayitlarini_dogrula,
                "dogrulanan_kayit": rapor.dogrulanan_kayit,
                "metromescit_kayitlari_dogrulandi": metromescit_kayitlarini_dogrula,
                "dogrulanan_metromescit": rapor.dogrulanan_metromescit,
                "yayinlanan_koordinat": rapor.yayinlanan_koordinat,
                "herkese_acik": rapor.herkese_acik_sonraki,
            },
            "scripts/koordinat_yayinla.py (OSM eşleştirmesi, kullanıcı onaylı eşik)",
        )
        self._bitir(kuru_calistirma)
        return rapor

    def geri_al(self, *, il: str, kuru_calistirma: bool = False) -> YayinRaporu:
        rapor = YayinRaporu(il=il, esik=None, kuru_calistirma=kuru_calistirma, geri_alma=True)
        il_id = self._il_kimligi(il)
        rapor.herkese_acik_onceki = self._yayin.herkese_acik_sayisi(il_id)
        rapor.geri_alinan = self._yayin.osm_yayinini_geri_al(il_id)
        rapor.herkese_acik_sonraki = self._yayin.herkese_acik_sayisi(il_id)
        self._yayin.denetim_kaydet(
            "koordinat_toplu_yayin_geri_al",
            il_id,
            {"geri_alinan": rapor.geri_alinan},
            "scripts/koordinat_yayinla.py --geri-al",
        )
        self._bitir(kuru_calistirma)
        return rapor

    def _il_kimligi(self, il: str) -> int:
        il_id = self._depo.il_kimligi(il)
        if il_id is None:
            raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
        return il_id

    def _bitir(self, kuru_calistirma: bool) -> None:
        if kuru_calistirma:
            self._oturum.rollback()
        else:
            self._oturum.commit()
