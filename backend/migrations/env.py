"""Alembic çalışma ortamı."""

from typing import Any

from alembic import context
from geoalchemy2 import alembic_helpers
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401 — tüm modelleri metadata'ya kaydeder
from app.core.config import ayarlari_getir
from app.models.temel import Taban

config = context.config
hedef_metadata = Taban.metadata

# PostGIS'in kendi tabloları bizim yönetimimizde değil; karşılaştırmaya girmesin
POSTGIS_TABLOLARI = {"spatial_ref_sys", "geography_columns", "geometry_columns"}


def _nesneyi_dahil_et(nesne: Any, ad: str | None, tur: str, yansitildi: bool, karsi: Any) -> bool:
    if tur == "table" and ad in POSTGIS_TABLOLARI:
        return False
    return bool(alembic_helpers.include_object(nesne, ad, tur, yansitildi, karsi))


def _veritabani_url() -> str:
    # Testler kendi adresini Config üzerinden verir; yoksa ortam değişkeninden okunur
    return config.attributes.get("veritabani_url") or ayarlari_getir().veritabani_url


def _ortak_ayarlar() -> dict[str, Any]:
    return {
        "target_metadata": hedef_metadata,
        "include_object": _nesneyi_dahil_et,
        "process_revision_directives": alembic_helpers.writer,
        "render_item": alembic_helpers.render_item,
        "compare_type": True,
        "compare_server_default": False,
    }


def cevrimdisi_calistir() -> None:
    context.configure(url=_veritabani_url(), literal_binds=True, **_ortak_ayarlar())
    with context.begin_transaction():
        context.run_migrations()


def cevrimici_calistir() -> None:
    motor = create_engine(_veritabani_url(), poolclass=pool.NullPool)
    with motor.connect() as baglanti:
        context.configure(connection=baglanti, **_ortak_ayarlar())
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    cevrimdisi_calistir()
else:
    cevrimici_calistir()
