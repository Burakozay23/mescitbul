"""Tüm modeller burada içe aktarılır; Alembic `Taban.metadata` üzerinden hepsini görür."""

from app.models.bolge import Il, Ilce, Mahalle
from app.models.denetim import DenetimKaydi
from app.models.katki import Fotograf, KonumOnerisi, KonumRaporu
from app.models.kaynak import DisKaynakKaydi, SenkronizasyonCalismasi, SenkronizasyonSorunu
from app.models.konum import Konum, KonumOzellikDegeri, OzellikTanimi, TesisTuru
from app.models.kullanici import Kullanici, Oturum
from app.models.namaz_vakti import NamazVaktiOnbellegi
from app.models.temel import Taban

__all__ = [
    "DenetimKaydi",
    "DisKaynakKaydi",
    "Fotograf",
    "Il",
    "Ilce",
    "Konum",
    "KonumOnerisi",
    "KonumOzellikDegeri",
    "KonumRaporu",
    "Kullanici",
    "Mahalle",
    "NamazVaktiOnbellegi",
    "Oturum",
    "OzellikTanimi",
    "SenkronizasyonCalismasi",
    "SenkronizasyonSorunu",
    "Taban",
    "TesisTuru",
]
