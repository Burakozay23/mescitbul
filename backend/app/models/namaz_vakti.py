"""İlçe + gün bazlı namaz vakti önbelleği. Kullanıcı konumu bu tabloda hiç tutulmaz."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Date, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import Taban, olusturulma_sutunu


class NamazVaktiOnbellegi(Taban):
    __tablename__ = "namaz_vakti_onbellegi"

    ilce_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ilceler.id", ondelete="CASCADE"), primary_key=True
    )
    tarih: Mapped[date] = mapped_column(Date, primary_key=True)
    kaynak: Mapped[str] = mapped_column(Text, primary_key=True)
    # {imsak, gunes, ogle, ikindi, aksam, yatsi}: saat dilimi bilgili ISO 8601 değerler
    vakitler: Mapped[Any] = mapped_column(JSONB, nullable=False)
    alinma_zamani: Mapped[datetime] = olusturulma_sutunu()
