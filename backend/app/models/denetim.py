"""Yönetici ve moderasyon işlemlerinin değiştirilemez kaydı.

Yalnızca ekleme yapılabilir: UPDATE ve DELETE, ilk göçteki bir tetikleyici (trigger)
tarafından veritabanı seviyesinde reddedilir. Bu, uygulama kodunda bir hata olsa bile geçerlidir.
"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Index, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import Taban, olusturulma_sutunu, uuid_pk


class DenetimKaydi(Taban):
    __tablename__ = "denetim_kayitlari"
    __table_args__ = (
        Index(None, "varlik_turu", "varlik_id", "zaman"),
        Index(None, "yapan_id", "zaman"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    # Kullanıcı silinse bile kim olduğu (id) kayıtta kalır; bu yüzden yabancı anahtar
    # ON DELETE ile değil, kısıtsız tutulur. Kişisel veri yok, yalnızca kimlik.
    yapan_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    eylem: Mapped[str] = mapped_column(Text, nullable=False)
    varlik_turu: Mapped[str] = mapped_column(Text, nullable=False)
    varlik_id: Mapped[str] = mapped_column(Text, nullable=False)
    onceki: Mapped[Any | None] = mapped_column(JSONB)
    sonraki: Mapped[Any | None] = mapped_column(JSONB)
    aciklama: Mapped[str | None] = mapped_column(Text)
    zaman: Mapped[datetime] = olusturulma_sutunu()
