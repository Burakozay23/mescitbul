"""Dış veri kaynakları için ortak tipler.

Her kaynak (cami listesi, istasyon listesi, ileride başkaları) ham kaydı aynı
biçimde `NormalizeKayit`a çevirir. İçe aktarma servisi yalnızca bu ortak biçimle
çalışır; kaynağın kendine özgü alan adlarını bilmez.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class NormalizeKayit:
    """Bir dış kaynak kaydının veritabanına yazılmaya hazır, temizlenmiş hâli."""

    dis_kimlik: str
    il_adi: str
    ilce_adi: str
    ad: str
    ad_ham: str
    ibadet_yeri_turu: str
    adres: str | None
    mahalle: str | None
    ozellikler: dict[str, bool] = field(default_factory=dict)

    def sozluk(self) -> dict[str, Any]:
        return {
            "dis_kimlik": self.dis_kimlik,
            "il_adi": self.il_adi,
            "ilce_adi": self.ilce_adi,
            "ad": self.ad,
            "ad_ham": self.ad_ham,
            "ibadet_yeri_turu": self.ibadet_yeri_turu,
            "adres": self.adres,
            "mahalle": self.mahalle,
            "ozellikler": dict(sorted(self.ozellikler.items())),
        }


@dataclass(frozen=True)
class DogrulamaHatasi:
    """Normalleştirilemeyen kayıt. Atılmaz; içe aktarma raporunda sebebiyle görünür."""

    sebep: str
    ayrinti: dict[str, Any] = field(default_factory=dict)
    dis_kimlik: str | None = None


class DisKaynakHatasi(Exception):
    """Dış kaynağa erişilemediğinde veya beklenmeyen bir yanıt geldiğinde fırlatılır."""
