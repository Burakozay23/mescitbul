"""Ortak test ayarları.

Entegrasyon testleri ayrı bir test veritabanı kullanır (geliştirme verisine dokunmaz):
    TEST_VERITABANI_URL=postgresql+psycopg://mescitbul:...@127.0.0.1:5432/mescitbul_test
(localhost yerine 127.0.0.1: Windows'ta localhost önce IPv6'ya gider ve bağlantı takılır.)
Veritabanına ulaşılamazsa entegrasyon testleri atlanmaz, HATA verir; böylece "testler geçti"
sanılırken aslında hiç çalışmamış olmaları engellenir. Yalnızca birim testleri için:
    pytest tests/unit
"""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine

BACKEND_KLASORU = Path(__file__).resolve().parent.parent

# Testler kaynağa özgü gerçek alan adlarını değil, uydurma eşlemeyi kullanır
os.environ["CAMI_LISTESI_ESLEME_DOSYASI"] = str(
    Path(__file__).resolve().parent / "veri" / "cami_listesi_ornek.json"
)
os.environ["ISTASYON_LISTESI_ESLEME_DOSYASI"] = str(
    Path(__file__).resolve().parent / "veri" / "istasyon_listesi_ornek.json"
)

VARSAYILAN_TEST_URL = (
    "postgresql+psycopg://mescitbul:gelistirme_sifresi_degistirin@127.0.0.1:5432/mescitbul_test"
)


def test_veritabani_url() -> str:
    return os.environ.get("TEST_VERITABANI_URL", VARSAYILAN_TEST_URL)


# pytest bu fonksiyonu test sanmasın
test_veritabani_url.__test__ = False  # type: ignore[attr-defined]


def alembic_yapilandirmasi() -> Config:
    yapilandirma = Config(str(BACKEND_KLASORU / "alembic.ini"))
    yapilandirma.set_main_option("script_location", str(BACKEND_KLASORU / "migrations"))
    yapilandirma.attributes["veritabani_url"] = test_veritabani_url()
    return yapilandirma


@pytest.fixture(scope="session")
def motor() -> Iterator[Engine]:
    """Test veritabanını en güncel şemaya getirir; oturum sonunda tamamen geri alır."""
    yapilandirma = alembic_yapilandirmasi()
    command.downgrade(yapilandirma, "base")  # önceki yarım kalmış çalışmalardan temizle
    command.upgrade(yapilandirma, "head")
    test_motoru = create_engine(test_veritabani_url())
    yield test_motoru
    test_motoru.dispose()
    command.downgrade(yapilandirma, "base")
