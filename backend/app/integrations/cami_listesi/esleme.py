"""Cami listesi kaynağına özgü alan adları.

Kaynağa özgü bilgiler (istek parametreleri, yanıt alanları, sütun kimlikleri) depoda tutulmaz;
yerel bir JSON dosyasından okunur. Varsayılan yol `backend/veri/yerel/cami_listesi.json`
(git dışı), `CAMI_LISTESI_ESLEME_DOSYASI` ortam değişkeniyle değiştirilebilir.

Beklenen yapı:
    {
      "istek": {"suzgec": "...", "pano": "...", "baslangic": "...", "adet": "..."},
      "yanit": {"kayitlar": "...", "toplam": "...", "devami_var": "..."},
      "temel_alanlar": {"<sütun>": "il" | "ilce" | "ad" | "adres"},
      "ozellikler": {"<sütun>": {"anahtar": "...", "etiket": "..."}},
      "deger_donusumu": {"<metin>": true | false}
    }
"""

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.integrations.ham_depo import BACKEND_KLASORU
from app.integrations.temel import DisKaynakHatasi

VARSAYILAN_ESLEME_DOSYASI = BACKEND_KLASORU / "veri" / "yerel" / "cami_listesi.json"
ORTAM_DEGISKENI = "CAMI_LISTESI_ESLEME_DOSYASI"
_GEREKLI_BOLUMLER = ("istek", "yanit", "temel_alanlar", "ozellikler", "deger_donusumu")


def esleme_yolu() -> Path:
    deger = os.environ.get(ORTAM_DEGISKENI)
    return Path(deger) if deger else VARSAYILAN_ESLEME_DOSYASI


@lru_cache
def _oku(yol: Path) -> dict[str, Any]:
    if not yol.exists():
        raise DisKaynakHatasi(f"Alan eşleme dosyası bulunamadı: {yol} (yerel dosya, git dışı)")
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict):
        raise DisKaynakHatasi(f"{yol} bir JSON nesnesi değil")
    eksik = [b for b in _GEREKLI_BOLUMLER if b not in veri]
    if eksik:
        raise DisKaynakHatasi(f"{yol} içinde eksik bölüm: {', '.join(eksik)}")
    return veri


def alan_eslemesini_yukle(yol: Path | None = None) -> dict[str, Any]:
    return _oku(yol or esleme_yolu())
