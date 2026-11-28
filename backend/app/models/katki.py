"""Kullanıcı katkıları: fotoğraflar, konum önerileri ve hata raporları.

Öneriler ayrı bir tabloda tutulur (K5): onaylanmamış veri yayındaki `konumlar` tablosunda
hiç bulunmadığı için herkese açık API'ye sızması yapısal olarak mümkün değildir.
"""

import uuid
from datetime import datetime
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.konum import IBADET_YERI_TURLERI
from app.models.temel import Taban, olusturulma_sutunu, secenek_kisiti, uuid_pk

FOTOGRAF_AMACLARI = ("konum", "kanit")
MODERASYON_DURUMLARI = ("gecici", "beklemede", "onaylandi", "reddedildi")
GPS_SONUCLARI = ("gecti", "yetersiz_dogruluk", "uzak", "eski_olcum", "istisna_talebi")
ONERI_TURLERI = ("yeni_konum", "duzeltme")
ONERI_DURUMLARI = ("beklemede", "inceleniyor", "onaylandi", "reddedildi", "geri_cekildi")
RAPOR_TURLERI = (
    "konum_yok",
    "kalici_kapali",
    "yanlis_koordinat",
    "yanlis_bilgi",
    "cift_kayit",
    "diger",
)
RAPOR_DURUMLARI = ("beklemede", "inceleniyor", "onaylandi", "reddedildi", "cozuldu")


class Fotograf(Taban):
    __tablename__ = "fotograflar"
    __table_args__ = (
        secenek_kisiti("amac", FOTOGRAF_AMACLARI),
        secenek_kisiti("moderasyon_durumu", MODERASYON_DURUMLARI),
        Index(None, "konum_id"),
        Index(None, "oneri_id"),
        Index(None, "yukleyen_id"),
        # Geçici dosya temizliği için
        Index(
            "ix_fotograflar_gecici",
            "olusturulma_zamani",
            postgresql_where=text("moderasyon_durumu = 'gecici'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    yukleyen_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    depolama_anahtari: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    # Bu dört değer sunucuda dosya içeriğinden okunur; istemcinin beyanına güvenilmez
    mime_turu: Mapped[str] = mapped_column(Text, nullable=False)
    genislik: Mapped[int] = mapped_column(Integer, nullable=False)
    yukseklik: Mapped[int] = mapped_column(Integer, nullable=False)
    boyut_bayt: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(Text, nullable=False)
    amac: Mapped[str] = mapped_column(Text, nullable=False)
    fotograf_turu: Mapped[str | None] = mapped_column(Text)
    konum_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id", ondelete="CASCADE")
    )
    oneri_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konum_onerileri.id", ondelete="CASCADE")
    )
    moderasyon_durumu: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'gecici'")
    )
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()
    silinme_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class _GpsAlanlari:
    """Öneri ve raporlarda ortak GPS doğrulama alanları.

    `cihaz_konumu` karar verildikten sonra saklama süresi dolunca NULL'lanır (K10).
    """

    cihaz_konumu: Mapped[object | None] = mapped_column(
        Geography("POINT", srid=4326, spatial_index=False)
    )
    cihaz_dogrulugu_m: Mapped[float | None] = mapped_column(Float)
    cihaz_olcum_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hedefe_uzaklik_m: Mapped[float | None] = mapped_column(Float)
    sahte_konum_isareti: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    gps_sonucu: Mapped[str] = mapped_column(Text, nullable=False)


class KonumOnerisi(_GpsAlanlari, Taban):
    __tablename__ = "konum_onerileri"
    __table_args__ = (
        secenek_kisiti("oneri_turu", ONERI_TURLERI),
        secenek_kisiti("durum", ONERI_DURUMLARI),
        secenek_kisiti("gps_sonucu", GPS_SONUCLARI),
        secenek_kisiti("ibadet_yeri_turu", IBADET_YERI_TURLERI),
        CheckConstraint(
            "oneri_turu <> 'duzeltme' OR hedef_konum_id IS NOT NULL",
            name="duzeltmede_hedef_zorunlu",
        ),
        Index(None, "durum", "olusturulma_zamani"),
        Index(None, "oneren_id"),
        Index("ix_konum_onerileri_geom", "geom", postgresql_using="gist"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    oneren_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    oneri_turu: Mapped[str] = mapped_column(Text, nullable=False)
    hedef_konum_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id")
    )
    ad: Mapped[str] = mapped_column(Text, nullable=False)
    ibadet_yeri_turu: Mapped[str] = mapped_column(Text, nullable=False)
    tesis_turu_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("tesis_turleri.id"), nullable=False
    )
    il_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("iller.id"), nullable=False)
    ilce_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ilceler.id"), nullable=False
    )
    mahalle: Mapped[str | None] = mapped_column(Text)
    adres: Mapped[str | None] = mapped_column(Text)
    bina_adi: Mapped[str | None] = mapped_column(Text)
    kat: Mapped[str | None] = mapped_column(Text)
    tarif: Mapped[str | None] = mapped_column(Text)
    aciklama: Mapped[str | None] = mapped_column(Text)
    geom: Mapped[object] = mapped_column(
        Geography("POINT", srid=4326, spatial_index=False), nullable=False
    )
    # {ozellik_anahtari: deger}; onayda konum_ozellik_degerleri tablosuna aktarılır
    ozellikler: Mapped[Any] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    olasi_cift_konum_idleri: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False, server_default=text("'{}'::uuid[]")
    )
    durum: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'beklemede'"))
    inceleyen_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    inceleme_notu: Mapped[str | None] = mapped_column(Text)
    inceleme_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sonuc_konum_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id")
    )
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()


class KonumRaporu(_GpsAlanlari, Taban):
    __tablename__ = "konum_raporlari"
    __table_args__ = (
        secenek_kisiti("rapor_turu", RAPOR_TURLERI),
        secenek_kisiti("durum", RAPOR_DURUMLARI),
        secenek_kisiti("gps_sonucu", GPS_SONUCLARI),
        Index(None, "durum", "olusturulma_zamani"),
        Index(None, "raporlayan_id"),
        Index(None, "konum_id"),
        # Aynı kullanıcı aynı konum için açık bir rapor varken yenisini açamaz
        Index(
            "uq_konum_raporlari_acik_rapor",
            "raporlayan_id",
            "konum_id",
            unique=True,
            postgresql_where=text("durum IN ('beklemede', 'inceleniyor')"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    konum_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id"), nullable=False
    )
    raporlayan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    rapor_turu: Mapped[str] = mapped_column(Text, nullable=False)
    aciklama: Mapped[str] = mapped_column(Text, nullable=False)
    kanit_fotograf_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("fotograflar.id"), nullable=False
    )
    durum: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'beklemede'"))
    inceleyen_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    inceleme_zamani: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cozum_notu: Mapped[str | None] = mapped_column(Text)
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()
