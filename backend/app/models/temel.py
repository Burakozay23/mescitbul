"""Tüm modellerin ortak tabanı ve yardımcıları."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, MetaData, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Kısıt ve indeks adları sabit bir kurala göre üretilir;
# böylece Alembic göçleri tekrarlanabilir olur.
ADLANDIRMA_KURALI = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Taban(DeclarativeBase):
    metadata = MetaData(naming_convention=ADLANDIRMA_KURALI)


def uuid_pk() -> Mapped[uuid.UUID]:
    """Sunucuda üretilen UUID birincil anahtar (sıralı kimlik sızdırmaz)."""
    return mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )


def olusturulma_sutunu() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


def guncellenme_sutunu() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


def secenek_kisiti(sutun: str, degerler: Sequence[str], ad: str | None = None) -> CheckConstraint:
    """Bir metin sütununu sabit bir değer kümesiyle sınırlar (PostgreSQL ENUM yerine).

    ENUM yerine CHECK kullanılmasının nedeni: Alembic'te değer eklemek/çıkarmak çok daha kolay.
    """
    liste = ", ".join(f"'{d}'" for d in degerler)
    return CheckConstraint(f"{sutun} IN ({liste})", name=ad or f"{sutun}_gecerli")
