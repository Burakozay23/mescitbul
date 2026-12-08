"""Yayındaki konumlar, tesis türleri ve genişletilebilir özellik sistemi."""

import uuid
from datetime import datetime
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Computed,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.temel import (
    Taban,
    guncellenme_sutunu,
    olusturulma_sutunu,
    secenek_kisiti,
    uuid_pk,
)

IBADET_YERI_TURLERI = ("cami", "mescit")
KOORDINAT_DURUMLARI = ("dogrulandi", "dogrulanmadi", "yok")
KOORDINAT_YONTEMLERI = ("kullanici_gps", "yonetici", "kaynak", "osm_eslesme", "geokod")
KAYNAKLAR = ("cami_listesi", "istasyon_listesi", "kullanici", "yonetici")
DOGRULAMA_DURUMLARI = ("dogrulanmadi", "dogrulandi")
KONUM_DURUMLARI = ("aktif", "kalici_kapali", "birlestirildi", "kaldirildi")
OZELLIK_VERI_TIPLERI = ("evet_hayir", "metin", "tam_sayi", "secim")

# Herkese açık görünürlük kuralı. Tek yerde tanımlıdır; kısmi indeks ve depo katmanı bunu kullanır.
HERKESE_ACIK_KOSUL = (
    "durum = 'aktif' AND dogrulama_durumu = 'dogrulandi' "
    "AND koordinat_durumu = 'dogrulandi' AND geom IS NOT NULL"
)

ARAMA_METNI_IFADESI = (
    "tr_normalize("
    "coalesce(ad, '') || ' ' || coalesce(bina_adi, '') || ' ' || "
    "coalesce(mahalle, '') || ' ' || coalesce(adres, ''))"
)


class TesisTuru(Taban):
    __tablename__ = "tesis_turleri"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    anahtar: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    etiket: Mapped[str] = mapped_column(Text, nullable=False)
    siralama: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    aktif_mi: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class Konum(Taban):
    __tablename__ = "konumlar"
    __table_args__ = (
        secenek_kisiti("ibadet_yeri_turu", IBADET_YERI_TURLERI),
        secenek_kisiti("koordinat_durumu", KOORDINAT_DURUMLARI),
        secenek_kisiti("koordinat_yontemi", KOORDINAT_YONTEMLERI),
        secenek_kisiti("kaynak", KAYNAKLAR),
        secenek_kisiti("dogrulama_durumu", DOGRULAMA_DURUMLARI),
        secenek_kisiti("durum", KONUM_DURUMLARI),
        # Koordinatı doğrulanmış bir kaydın koordinatı olmak zorunda
        CheckConstraint(
            "koordinat_durumu <> 'dogrulandi' OR geom IS NOT NULL",
            name="dogrulanmis_koordinat_dolu",
        ),
        CheckConstraint(
            "koordinat_guveni IS NULL OR koordinat_guveni BETWEEN 0 AND 100",
            name="koordinat_guveni_aralik",
        ),
        # Herkese açık sorgular yalnızca yayındaki kayıtları tarar
        Index(
            "ix_konumlar_geom_herkese_acik",
            "geom",
            postgresql_using="gist",
            postgresql_where=text(HERKESE_ACIK_KOSUL),
        ),
        Index("ix_konumlar_geom", "geom", postgresql_using="gist"),
        Index(
            "ix_konumlar_arama_metni_trgm",
            "arama_metni",
            postgresql_using="gin",
            postgresql_ops={"arama_metni": "gin_trgm_ops"},
        ),
        Index(None, "ilce_id"),
        Index(None, "il_id"),
        Index(None, "durum"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    ad: Mapped[str] = mapped_column(Text, nullable=False)
    ibadet_yeri_turu: Mapped[str] = mapped_column(Text, nullable=False)
    tesis_turu_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("tesis_turleri.id"), nullable=False
    )
    bina_adi: Mapped[str | None] = mapped_column(Text)
    kat: Mapped[str | None] = mapped_column(Text)  # "-2", "Zemin", "B1" gibi metin değerler
    tarif: Mapped[str | None] = mapped_column(Text)
    aciklama: Mapped[str | None] = mapped_column(Text)
    il_id: Mapped[int] = mapped_column(SmallInteger, ForeignKey("iller.id"), nullable=False)
    ilce_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ilceler.id"), nullable=False
    )
    mahalle: Mapped[str | None] = mapped_column(Text)
    adres: Mapped[str | None] = mapped_column(Text)
    # Koordinatın tek doğruluk kaynağı. Ayrı enlem/boylam sütunu yok.
    geom: Mapped[object | None] = mapped_column(Geography("POINT", srid=4326, spatial_index=False))
    koordinat_durumu: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'yok'")
    )
    koordinat_yontemi: Mapped[str | None] = mapped_column(Text)
    # 0–100. Otomatik bulunan koordinatın ne kadar güvenilir olduğu (ör. OSM eşleşme puanı).
    # Haritada gösterme kararı bu puana ve onaylanan eşiğe göre verilir.
    koordinat_guveni: Mapped[int | None] = mapped_column(SmallInteger)
    kaynak: Mapped[str] = mapped_column(Text, nullable=False)
    dogrulama_durumu: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'dogrulanmadi'")
    )
    durum: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'aktif'"))
    birlestirildigi_konum_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id")
    )
    # Kullanıcı/yönetici tarafından düzeltilmiş, dış senkronizasyonun üzerine yazamayacağı alanlar
    kilitli_alanlar: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'::text[]")
    )
    arama_metni: Mapped[str] = mapped_column(Text, Computed(ARAMA_METNI_IFADESI, persisted=True))
    olusturan_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("kullanicilar.id", ondelete="SET NULL")
    )
    olusturulma_zamani: Mapped[datetime] = olusturulma_sutunu()
    guncellenme_zamani: Mapped[datetime] = guncellenme_sutunu()


class OzellikTanimi(Taban):
    __tablename__ = "ozellik_tanimlari"
    __table_args__ = (secenek_kisiti("veri_tipi", OZELLIK_VERI_TIPLERI),)

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    anahtar: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    etiket: Mapped[str] = mapped_column(Text, nullable=False)
    aciklama: Mapped[str | None] = mapped_column(Text)
    veri_tipi: Mapped[str] = mapped_column(Text, nullable=False)
    secenekler: Mapped[Any | None] = mapped_column(JSONB)
    aktif_mi: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    filtrelenebilir_mi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    siralama: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))


class KonumOzellikDegeri(Taban):
    __tablename__ = "konum_ozellik_degerleri"
    __table_args__ = (
        UniqueConstraint("konum_id", "ozellik_tanimi_id"),
        secenek_kisiti("kaynak", KAYNAKLAR),
        Index(None, "ozellik_tanimi_id", "deger"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    konum_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("konumlar.id", ondelete="CASCADE"), nullable=False
    )
    ozellik_tanimi_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("ozellik_tanimlari.id"), nullable=False
    )
    # Tipi, tanımdaki veri_tipi'ne göre servis katmanında doğrulanır
    deger: Mapped[Any] = mapped_column(JSONB, nullable=False)
    # Değer bazında kaynak: Kaynak senkronizasyonu kullanıcının doğruladığı değerin üzerine yazmaz
    kaynak: Mapped[str] = mapped_column(Text, nullable=False)
    dogrulandi_mi: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    guncellenme_zamani: Mapped[datetime] = guncellenme_sutunu()
