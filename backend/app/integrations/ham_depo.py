"""Dış kaynaktan gelen ham yanıtları diske yazar ve geri okur.

Ham yanıt "bu bilgi nereden geldi?" sorusunun kanıtıdır ve kaynağa yeniden istek atmadan
tekrar işlemeyi sağlar. Klasör git dışındadır (`backend/veri/ham/`).
"""

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.metin import tr_normalize
from app.integrations.temel import DisKaynakHatasi

BACKEND_KLASORU = Path(__file__).resolve().parents[2]
VARSAYILAN_HAM_KOK = BACKEND_KLASORU / "veri" / "ham"
_SAYFA_DESENI = re.compile(r"^sayfa_(\d{6})\.json$")


def calisma_klasoru_olustur(kaynak: str, etiket: str, kok: Path = VARSAYILAN_HAM_KOK) -> Path:
    """Ör. veri/ham/diyanet_harezmi/20261207T101500Z_istanbul/"""
    zaman = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    # tr_normalize: "İstanbul" → "istanbul" (str.lower() "i̇stanbul" üretir)
    guvenli_etiket = re.sub(r"[^a-z0-9_]+", "_", tr_normalize(etiket)).strip("_") or "tum"
    klasor = kok / kaynak / f"{zaman}_{guvenli_etiket}"
    klasor.mkdir(parents=True, exist_ok=False)
    return klasor


def sayfa_yaz(klasor: Path, offset: int, govde: dict[str, Any]) -> Path:
    yol = klasor / f"sayfa_{offset:06d}.json"
    yol.write_text(json.dumps(govde, ensure_ascii=False, indent=1), encoding="utf-8")
    return yol


def dosya_yaz(klasor: Path, ad: str, govde: dict[str, Any]) -> Path:
    """Sayfalı olmayan kaynaklar için adı belli bir ham dosya (ör. osm/sinirlar.json)."""
    if not re.fullmatch(r"[a-z0-9_]+", ad):
        raise ValueError(f"Geçersiz dosya adı: {ad}")
    yol = klasor / f"{ad}.json"
    yol.write_text(json.dumps(govde, ensure_ascii=False), encoding="utf-8")
    return yol


def dosya_oku(klasor: Path, ad: str) -> dict[str, Any]:
    yol = klasor / f"{ad}.json"
    if not yol.exists():
        raise DisKaynakHatasi(f"{yol} bulunamadı.")
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict):
        raise DisKaynakHatasi(f"{yol} bir JSON nesnesi değil.")
    return veri


def ust_bilgi_yaz(klasor: Path, bilgi: dict[str, Any]) -> None:
    (klasor / "ust_bilgi.json").write_text(
        json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def ust_bilgi_oku(klasor: Path) -> dict[str, Any]:
    yol = klasor / "ust_bilgi.json"
    if not yol.exists():
        raise DisKaynakHatasi(f"{yol} bulunamadı; klasör bir içe aktarma çıktısı değil.")
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict):
        raise DisKaynakHatasi(f"{yol} bir JSON nesnesi değil.")
    return veri


def sayfalari_oku(klasor: Path) -> Iterator[dict[str, Any]]:
    """Kaydedilmiş sayfaları offset sırasıyla döndürür."""
    sayfalar = sorted(
        (int(m.group(1)), yol) for yol in klasor.iterdir() if (m := _SAYFA_DESENI.match(yol.name))
    )
    if not sayfalar:
        raise DisKaynakHatasi(f"{klasor} içinde sayfa_*.json bulunamadı.")
    for _, yol in sayfalar:
        govde = json.loads(yol.read_text(encoding="utf-8"))
        if not isinstance(govde, dict):
            raise DisKaynakHatasi(f"{yol} bir JSON nesnesi değil.")
        yield govde
