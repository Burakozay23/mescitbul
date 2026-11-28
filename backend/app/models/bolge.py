"""İl ve ilçeler. Şehir hiçbir yerde sabit kodlanmaz; hepsi bu tablolardan gelir."""

import uuid

from geoalchemy2 import Geometry
from sqlalchemy import ARRAY, ForeignKey, Index, SmallInteger, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import Taban, uuid_pk


class Il(Taban):
    __tablename__ = "iller"
    __table_args__ = (Index(None, "sinir", postgresql_using="gist"),)

    # Plaka kodu (1–81)
    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    ad: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    sinir: Mapped[object | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False)
    )


class Ilce(Taban):
    __tablename__ = "ilceler"
    __table_args__ = (
        UniqueConstraint("il_id", "ad"),
        Index(None, "sinir", postgresql_using="gist"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    il_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("iller.id"), nullable=False)
    ad: Mapped[str] = mapped_column(Text, nullable=False)
    # Kaynaklarda farklı yazılan adlar (ör. "Eyüp" → "Eyüpsultan")
    alternatif_adlar: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")
    )
    diyanet_ilce_kimligi: Mapped[str | None] = mapped_column(Text)  # namaz vakti API'si için
    sinir: Mapped[object | None] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326, spatial_index=False)
    )
