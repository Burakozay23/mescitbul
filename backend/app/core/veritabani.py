"""Veritabanı motoru ve oturum yönetimi."""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import ayarlari_getir


@lru_cache
def motoru_getir() -> Engine:
    ayarlar = ayarlari_getir()
    return create_engine(
        ayarlar.veritabani_url,
        pool_pre_ping=True,  # kopmuş bağlantıları kullanmadan önce yakalar
        pool_size=5,
        max_overflow=10,
    )


@lru_cache
def _oturum_fabrikasi() -> sessionmaker[Session]:
    return sessionmaker(bind=motoru_getir(), autoflush=False, expire_on_commit=False)


def oturum_ac() -> Iterator[Session]:
    """FastAPI bağımlılığı: her istek için bir oturum açar ve sonunda kapatır."""
    oturum = _oturum_fabrikasi()()
    try:
        yield oturum
    finally:
        oturum.close()
