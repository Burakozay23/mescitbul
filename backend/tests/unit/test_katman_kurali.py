"""Rota dosyaları veritabanına doğrudan erişmez: API → Servis → Depo.

Rotalar yalnızca servisleri (bağımlılıklar üzerinden), şemaları ve FastAPI'yi kullanır.
"""

import ast
from pathlib import Path

import pytest

ROTA_KLASORU = Path(__file__).resolve().parents[2] / "app" / "api" / "v1"
YASAK_ONEKLER = ("sqlalchemy", "app.models", "app.repositories", "app.core.veritabani")


def _ice_aktarimlar(dosya: Path) -> list[str]:
    agac = ast.parse(dosya.read_text(encoding="utf-8"))
    adlar: list[str] = []
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Import):
            adlar.extend(a.name for a in dugum.names)
        elif isinstance(dugum, ast.ImportFrom) and dugum.module:
            adlar.append(dugum.module)
    return adlar


ROTA_DOSYALARI = sorted(p for p in ROTA_KLASORU.glob("*.py") if p.name != "__init__.py")


def test_rota_dosyalari_bulundu() -> None:
    assert {p.name for p in ROTA_DOSYALARI} >= {"konumlar.py", "saglik.py"}


@pytest.mark.parametrize("dosya", ROTA_DOSYALARI, ids=lambda p: p.name)
def test_rotada_veritabani_erisimi_yok(dosya: Path) -> None:
    yasaklar = [a for a in _ice_aktarimlar(dosya) if a.startswith(YASAK_ONEKLER)]
    assert yasaklar == [], f"{dosya.name} doğrudan veritabanı katmanını içe aktarıyor"
