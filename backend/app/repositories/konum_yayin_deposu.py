"""Konumların toplu yayınlanma (görünürlük) işlemleri."""

from typing import Any, cast

from sqlalchemy import CursorResult, Result, func, select, text, update
from sqlalchemy.orm import Session

from app.models import DenetimKaydi, Konum
from app.models.konum import HERKESE_ACIK_KOSUL

OSM_YONTEMI = "osm_eslesme"
DIYANET_KAYNAGI = "diyanet_harezmi"


def _etkilenen(sonuc: Result[Any]) -> int:
    """UPDATE sonucunun etkilediği satır sayısı (çalışma anında CursorResult döner)."""
    return int(cast(CursorResult[Any], sonuc).rowcount or 0)


class KonumYayinDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def diyanet_kayitlarini_dogrula(self, il_id: int) -> int:
        """Diyanet kaynaklı, henüz doğrulanmamış aktif konumları 'dogrulandi' yapar."""
        return self.kaynak_kayitlarini_dogrula(il_id, DIYANET_KAYNAGI)

    def kaynak_kayitlarini_dogrula(self, il_id: int, kaynak: str) -> int:
        """Verilen kaynaktan gelen, henüz doğrulanmamış aktif konumları 'dogrulandi' yapar."""
        sonuc = self._oturum.execute(
            update(Konum)
            .where(
                Konum.il_id == il_id,
                Konum.kaynak == kaynak,
                Konum.durum == "aktif",
                Konum.dogrulama_durumu == "dogrulanmadi",
            )
            .values(dogrulama_durumu="dogrulandi")
        )
        return _etkilenen(sonuc)

    def osm_koordinatlarini_yayinla(self, il_id: int, esik: int) -> int:
        """Güveni eşiğin üstündeki OSM eşleşmesi koordinatlarını 'dogrulandi' yapar."""
        sonuc = self._oturum.execute(
            update(Konum)
            .where(
                Konum.il_id == il_id,
                Konum.koordinat_yontemi == OSM_YONTEMI,
                Konum.koordinat_durumu == "dogrulanmadi",
                Konum.koordinat_guveni >= esik,
                Konum.geom.is_not(None),
            )
            .values(koordinat_durumu="dogrulandi")
        )
        return _etkilenen(sonuc)

    def osm_yayinini_geri_al(self, il_id: int) -> int:
        """Yayınlanmış OSM eşleşmesi koordinatlarını yeniden 'dogrulanmadi' yapar.

        Yalnızca otomatik (osm_eslesme) koordinatlara dokunur; kullanıcı/yönetici koordinatları
        etkilenmez.
        """
        sonuc = self._oturum.execute(
            update(Konum)
            .where(
                Konum.il_id == il_id,
                Konum.koordinat_yontemi == OSM_YONTEMI,
                Konum.koordinat_durumu == "dogrulandi",
            )
            .values(koordinat_durumu="dogrulanmadi")
        )
        return _etkilenen(sonuc)

    def herkese_acik_sayisi(self, il_id: int) -> int:
        return int(
            self._oturum.scalar(
                select(func.count())
                .select_from(Konum)
                .where(Konum.il_id == il_id, text(HERKESE_ACIK_KOSUL))
            )
            or 0
        )

    def denetim_kaydet(
        self, eylem: str, il_id: int, sonraki: dict[str, object], aciklama: str
    ) -> None:
        self._oturum.add(
            DenetimKaydi(
                yapan_id=None,  # sunucu betiği
                eylem=eylem,
                varlik_turu="konum",
                varlik_id=f"il:{il_id}",
                sonraki=sonraki,
                aciklama=aciklama,
            )
        )
