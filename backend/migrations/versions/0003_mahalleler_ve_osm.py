"""Mahalle sınırları, OSM dış kaynağı ve koordinat güven puanı.

- `mahalleler`: OSM mahalle sınırları (koordinat eşleştirmesi için).
- `dis_kaynak_kayitlari` ve `senkronizasyon_calismalari`: yeni kaynak türü `osm`.
- `konumlar.koordinat_guveni`: otomatik bulunan koordinatın 0–100 güven puanı.

Alembic CHECK kısıtı değişikliklerini otomatik algılamadığı için kısıtlar elle yazılmıştır.

Revizyon: 0003
Önceki: 0002
Oluşturulma: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ESKI_KAYNAKLAR = "kaynak IN ('cami_listesi', 'istasyon_listesi')"
YENI_KAYNAKLAR = "kaynak IN ('cami_listesi', 'istasyon_listesi', 'osm')"
KAYNAK_KISITLARI = (
    ("dis_kaynak_kayitlari", "ck_dis_kaynak_kayitlari_kaynak_gecerli"),
    ("senkronizasyon_calismalari", "ck_senkronizasyon_calismalari_kaynak_gecerli"),
)


def upgrade() -> None:
    op.create_geospatial_table(
        "mahalleler",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("il_id", sa.SmallInteger(), nullable=False),
        sa.Column("ilce_id", sa.UUID(), nullable=False),
        sa.Column("ad", sa.Text(), nullable=False),
        sa.Column("osm_kimligi", sa.BigInteger(), nullable=False),
        sa.Column(
            "sinir",
            Geometry(
                geometry_type="MULTIPOLYGON",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
                nullable=False,
            ),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["il_id"], ["iller.id"], name=op.f("fk_mahalleler_il_id_iller")),
        sa.ForeignKeyConstraint(
            ["ilce_id"], ["ilceler.id"], name=op.f("fk_mahalleler_ilce_id_ilceler")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mahalleler")),
        sa.UniqueConstraint("osm_kimligi", name=op.f("uq_mahalleler_osm_kimligi")),
    )
    op.create_index(op.f("ix_mahalleler_ilce_id"), "mahalleler", ["ilce_id"], unique=False)
    op.create_geospatial_index(
        op.f("ix_mahalleler_sinir"),
        "mahalleler",
        ["sinir"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )

    op.add_column("konumlar", sa.Column("koordinat_guveni", sa.SmallInteger(), nullable=True))
    op.create_check_constraint(
        op.f("ck_konumlar_koordinat_guveni_aralik"),
        "konumlar",
        "koordinat_guveni IS NULL OR koordinat_guveni BETWEEN 0 AND 100",
    )

    for tablo, kisit in KAYNAK_KISITLARI:
        op.drop_constraint(op.f(kisit), tablo, type_="check")
        op.create_check_constraint(op.f(kisit), tablo, YENI_KAYNAKLAR)


def downgrade() -> None:
    # 'osm' kayıtları varken eski kısıt kurulamaz; önce onlar silinir
    op.execute(
        "DELETE FROM senkronizasyon_sorunlari WHERE calisma_id IN "
        "(SELECT id FROM senkronizasyon_calismalari WHERE kaynak = 'osm')"
    )
    op.execute("DELETE FROM dis_kaynak_kayitlari WHERE kaynak = 'osm'")
    op.execute("DELETE FROM senkronizasyon_calismalari WHERE kaynak = 'osm'")
    for tablo, kisit in KAYNAK_KISITLARI:
        op.drop_constraint(op.f(kisit), tablo, type_="check")
        op.create_check_constraint(op.f(kisit), tablo, ESKI_KAYNAKLAR)

    op.drop_constraint(op.f("ck_konumlar_koordinat_guveni_aralik"), "konumlar", type_="check")
    op.drop_column("konumlar", "koordinat_guveni")

    op.drop_geospatial_index(
        op.f("ix_mahalleler_sinir"),
        table_name="mahalleler",
        postgresql_using="gist",
        column_name="sinir",
    )
    op.drop_index(op.f("ix_mahalleler_ilce_id"), table_name="mahalleler")
    op.drop_geospatial_table("mahalleler")
