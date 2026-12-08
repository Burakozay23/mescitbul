"""Dış veri kaynakları (cami listesi, istasyon listesi) ve senkronizasyon kayıtları."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import Taban, olusturulma_sutunu, secenek_kisiti, uuid_pk

# osm: OpenStreetMap ibadet yeri noktaları (koordinat eşleştirmesi için, ODbL lisanslı)
DIS_KAYNAKLAR = ("cami_listesi", "istasyon_listesi", "osm")
CALISMA_DURUMLARI = ("calisiyor", "tamamlandi", "basarisiz")
SORUN_TURLERI = (
    "dogrulama_hatasi",
    "cakisma",
    "olasi_cift",
    "koordinat_yok",
    "kaynakta_kayboldu",
)


class SenkronizasyonCalismasi(Taban):
    __tablename__ = "senkronizasyon_calismalari"
    __table_args__ = (
        secenek_kisiti("kaynak", DIS_KAYNAKLAR),
        secenek_kisiti("durum", CALISMA_DURUMLARI),
        Index(None, "kaynak", "baslangic"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    kaynak: Mapped[str] = mapped_column(Text, nullable=False)
    baslangic: Mapped[datetime] = olusturulma_sutunu()
    bitis: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    durum: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'calisiyor'"))
    parametreler: Mapped[Any] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    eklenen: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    guncellenen: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    degismeyen: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    atlanan: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    hatali: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    cakisan: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    baslatan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )


class DisKaynakKaydi(Taban):
    """Kaynaktan gelen her kaydın ham hâli ve normalize edilmiş hâli (denetim için)."""

    __tablename__ = "dis_kaynak_kayitlari"
    __table_args__ = (
        UniqueConstraint("kaynak", "dis_kimlik"),
        secenek_kisiti("kaynak", DIS_KAYNAKLAR),
        Index(None, "konum_id"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    kaynak: Mapped[str] = mapped_column(Text, nullable=False)
    # Kaynak kayıt kimliği vermediği için il + ilçe + normalize(ad) özetinden üretilir
    dis_kimlik: Mapped[str] = mapped_column(Text, nullable=False)
    konum_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id", ondelete="SET NULL")
    )
    ham_veri: Mapped[Any] = mapped_column(JSONB, nullable=False)
    normalize_veri: Mapped[Any | None] = mapped_column(JSONB)
    icerik_ozeti: Mapped[str] = mapped_column(Text, nullable=False)
    ilk_gorulme: Mapped[datetime] = olusturulma_sutunu()
    son_gorulme: Mapped[datetime] = olusturulma_sutunu()
    kaynakta_var_mi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    son_calisma_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("senkronizasyon_calismalari.id", ondelete="SET NULL")
    )


class SenkronizasyonSorunu(Taban):
    """Geçersiz kayıtlar sessizce atılmaz; burada sebepleriyle görünür kalır."""

    __tablename__ = "senkronizasyon_sorunlari"
    __table_args__ = (
        secenek_kisiti("sorun_turu", SORUN_TURLERI),
        Index(None, "calisma_id"),
        Index(
            "ix_senkronizasyon_sorunlari_acik",
            "sorun_turu",
            postgresql_where=text("NOT cozuldu_mu"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    calisma_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("senkronizasyon_calismalari.id", ondelete="CASCADE"),
        nullable=False,
    )
    dis_kimlik: Mapped[str | None] = mapped_column(Text)
    sorun_turu: Mapped[str] = mapped_column(Text, nullable=False)
    ayrinti: Mapped[Any] = mapped_column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    cozuldu_mu: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    cozen_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
