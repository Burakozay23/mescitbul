"""İstasyon listesi kaynağına özgü sayfa yolları ve alan adları.

Kaynağa özgü bilgiler depoda tutulmaz; yerel bir JSON dosyasından okunur. Varsayılan yol
`backend/veri/yerel/istasyon_listesi.json` (git dışı), `ISTASYON_LISTESI_ESLEME_DOSYASI`
ortam değişkeniyle değiştirilebilir.

Beklenen yapı:
    {
      "sayfa": {"ana_sayfa": "...", "hat": ".../{hat}", "hat_baglantisi_deseni": "<regex>",
                "gomulu_parca_deseni": "<regex; 1. grup JSON metni>"},
      "bolumler": {"duraklar": "...", "fizikseller": "..."},
      "durak": {"kimlik", "ad", "sira", "fiziksel", "slug", "kat", "tarif", "notlar",
                "yer_altinda", "turnike_cikisi"},
      "fiziksel": {"ad", "durum", "aktif", "dogrulama_kaynagi", "dogrulama_zamani", "abdest",
                   "abdest_yeri", "onerilmez"},
      "durum_degerleri": {"<kaynaktaki>": "var" | "yok" | "bilinmiyor"},
      "dogrulama_degerleri": {"<kaynaktaki>": "yerinde" | "bildirim"}
    }
"""

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.integrations.ham_depo import BACKEND_KLASORU
from app.integrations.temel import DisKaynakHatasi

VARSAYILAN_ESLEME_DOSYASI = BACKEND_KLASORU / "veri" / "yerel" / "istasyon_listesi.json"
ORTAM_DEGISKENI = "ISTASYON_LISTESI_ESLEME_DOSYASI"


@dataclass(frozen=True)
class IstasyonEslemesi:
    ana_sayfa: str
    hat_yolu: str
    hat_baglantisi: re.Pattern[str]
    gomulu_parca: re.Pattern[str]
    duraklar: str
    fizikseller: str
    durak: dict[str, str]
    fiziksel: dict[str, str]
    durum_degerleri: dict[str, str]
    dogrulama_degerleri: dict[str, str]

    @classmethod
    def sozlukten(cls, veri: dict[str, Any]) -> "IstasyonEslemesi":
        try:
            sayfa, bolumler = veri["sayfa"], veri["bolumler"]
            return cls(
                ana_sayfa=sayfa["ana_sayfa"],
                hat_yolu=sayfa["hat"],
                hat_baglantisi=re.compile(sayfa["hat_baglantisi_deseni"]),
                gomulu_parca=re.compile(sayfa["gomulu_parca_deseni"]),
                duraklar=bolumler["duraklar"],
                fizikseller=bolumler["fizikseller"],
                durak=dict(veri["durak"]),
                fiziksel=dict(veri["fiziksel"]),
                durum_degerleri=dict(veri["durum_degerleri"]),
                dogrulama_degerleri=dict(veri["dogrulama_degerleri"]),
            )
        except (KeyError, TypeError, re.error) as hata:
            raise DisKaynakHatasi(f"İstasyon eşleme dosyası eksik veya hatalı: {hata}") from hata


def esleme_yolu() -> Path:
    deger = os.environ.get(ORTAM_DEGISKENI)
    return Path(deger) if deger else VARSAYILAN_ESLEME_DOSYASI


@lru_cache
def _oku(yol: Path) -> IstasyonEslemesi:
    if not yol.exists():
        raise DisKaynakHatasi(f"Alan eşleme dosyası bulunamadı: {yol} (yerel dosya, git dışı)")
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict):
        raise DisKaynakHatasi(f"{yol} bir JSON nesnesi değil")
    return IstasyonEslemesi.sozlukten(veri)


def eslemeyi_yukle(yol: Path | None = None) -> IstasyonEslemesi:
    return _oku(yol or esleme_yolu())
