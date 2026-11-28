"""Kullanıcılar ve oturumlar."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import (
    Taban,
    guncellenme_sutunu,
    olusturulma_sutunu,
    secenek_kisiti,
    uuid_pk,
)

ROLLER = ("kullanici", "yonetici")
ISTEMCI_TURLERI = ("mobil", "yonetim")


class Kullanici(Taban):
    __tablename__ = "kullanicilar"
    __table_args__ = (secenek_kisiti("rol", ROLLER),)

    id: Mapped[uuid.UUID] = uuid_pk()
    # Google ID token'ındaki `sub`. Google token'larının kendisi saklanmaz.
    google_kimligi: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    eposta: Mapped[str] = mapped_column(Text, nullable=False)
    gorunen_ad: Mapped[str | None] = mapped_column(Text)
    # Rol asla istemciden alınmaz; yalnızca sunucu ve create_admin scripti değiştirir.
    rol: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'kullanici'"))
    aktif_mi: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    silme_talep_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    son_giris_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()
    guncellenme_zamani: Mapped[datetime] = guncellenme_sutunu()


class Oturum(Taban):
    """Yenileme token'ları. Ham token değil, yalnızca SHA-256 özeti saklanır."""

    __tablename__ = "oturumlar"
    __table_args__ = (
        secenek_kisiti("istemci_turu", ISTEMCI_TURLERI),
        Index(None, "kullanici_id"),
        Index(None, "aile_kimligi"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    kullanici_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="CASCADE"), nullable=False
    )
    token_ozeti: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # Dönen token zinciri: eski bir token tekrar kullanılırsa zincirin tamamı iptal edilir.
    aile_kimligi: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    istemci_turu: Mapped[str] = mapped_column(Text, nullable=False)
    gecerlilik_bitisi: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    son_kullanim_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    iptal_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()
