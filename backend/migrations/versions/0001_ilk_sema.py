"""İlk şema: eklentiler, Türkçe normalleştirme fonksiyonu ve tüm tablolar.

Tasarım: docs/database.md

Revizyon: 0001
Önceki: yok
Oluşturulma: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography, Geometry
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Türkçe arama için değişmez (IMMUTABLE) normalleştirme fonksiyonu.
# Sıra önemli:
#   1) normalize(NFC): "I" + birleşik nokta (U+0307) gibi ayrık yazımları tek karaktere indirir
#   2) Türkçe büyük harfler elle küçültülür (İ→i, I→ı); lower() yerel ayara güvenilmeden
#      COLLATE "C" ile yalnızca ASCII harfler için kullanılır, böylece sonuç her sunucuda aynıdır
#   3) Aksanlar katlanır (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u, â→a, î→i, û→u), artık U+0307 silinir
#   4) Fazla boşluklar teke indirilir
TR_NORMALIZE_SQL = """
CREATE FUNCTION tr_normalize(metin text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
AS $$
    SELECT btrim(regexp_replace(
        translate(
            lower(translate(normalize(metin, NFC), 'İIÇĞÖŞÜÂÎÛ', 'iıçğöşüâîû') COLLATE "C"),
            'çğıöşüâîû\u0307', 'cgiosuaiu'
        ),
        '\\s+', ' ', 'g'
    ))
$$;
"""

DENETIM_KORUMASI_SQL = """
CREATE FUNCTION denetim_kaydi_degistirilemez() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'denetim_kayitlari yalnizca eklenebilir; % islemi reddedildi', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END
$$;

CREATE TRIGGER denetim_kayitlari_guncelleme_silme_yasak
    BEFORE UPDATE OR DELETE ON denetim_kayitlari
    FOR EACH ROW EXECUTE FUNCTION denetim_kaydi_degistirilemez();

CREATE TRIGGER denetim_kayitlari_bosaltma_yasak
    BEFORE TRUNCATE ON denetim_kayitlari
    FOR EACH STATEMENT EXECUTE FUNCTION denetim_kaydi_degistirilemez();
"""


def upgrade() -> None:
    # postgis/postgis Docker imajı postgis'i zaten kurar; IF NOT EXISTS ikisinde de çalışır
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(TR_NORMALIZE_SQL)

    op.create_table(
        "denetim_kayitlari",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("yapan_id", sa.UUID(), nullable=True),
        sa.Column("eylem", sa.Text(), nullable=False),
        sa.Column("varlik_turu", sa.Text(), nullable=False),
        sa.Column("varlik_id", sa.Text(), nullable=False),
        sa.Column("onceki", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("sonraki", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("aciklama", sa.Text(), nullable=True),
        sa.Column(
            "zaman", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_denetim_kayitlari")),
    )
    op.create_index(
        op.f("ix_denetim_kayitlari_varlik_turu_varlik_id_zaman"),
        "denetim_kayitlari",
        ["varlik_turu", "varlik_id", "zaman"],
        unique=False,
    )
    op.create_index(
        op.f("ix_denetim_kayitlari_yapan_id_zaman"),
        "denetim_kayitlari",
        ["yapan_id", "zaman"],
        unique=False,
    )
    op.create_geospatial_table(
        "iller",
        sa.Column("id", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("ad", sa.Text(), nullable=False),
        sa.Column(
            "sinir",
            Geometry(
                geometry_type="MULTIPOLYGON",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_iller")),
        sa.UniqueConstraint("ad", name=op.f("uq_iller_ad")),
    )
    op.create_geospatial_index(
        op.f("ix_iller_sinir"),
        "iller",
        ["sinir"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_table(
        "kullanicilar",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("google_kimligi", sa.Text(), nullable=False),
        sa.Column("eposta", sa.Text(), nullable=False),
        sa.Column("gorunen_ad", sa.Text(), nullable=True),
        sa.Column("rol", sa.Text(), server_default=sa.text("'kullanici'"), nullable=False),
        sa.Column("aktif_mi", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("silme_talep_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("son_giris_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "guncellenme_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "rol IN ('kullanici', 'yonetici')", name=op.f("ck_kullanicilar_rol_gecerli")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kullanicilar")),
        sa.UniqueConstraint("google_kimligi", name=op.f("uq_kullanicilar_google_kimligi")),
    )
    op.create_table(
        "ozellik_tanimlari",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("anahtar", sa.Text(), nullable=False),
        sa.Column("etiket", sa.Text(), nullable=False),
        sa.Column("aciklama", sa.Text(), nullable=True),
        sa.Column("veri_tipi", sa.Text(), nullable=False),
        sa.Column("secenekler", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("aktif_mi", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "filtrelenebilir_mi", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("siralama", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.CheckConstraint(
            "veri_tipi IN ('evet_hayir', 'metin', 'tam_sayi', 'secim')",
            name=op.f("ck_ozellik_tanimlari_veri_tipi_gecerli"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ozellik_tanimlari")),
        sa.UniqueConstraint("anahtar", name=op.f("uq_ozellik_tanimlari_anahtar")),
    )
    op.create_table(
        "tesis_turleri",
        sa.Column("id", sa.SmallInteger(), nullable=False),
        sa.Column("anahtar", sa.Text(), nullable=False),
        sa.Column("etiket", sa.Text(), nullable=False),
        sa.Column("siralama", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("aktif_mi", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tesis_turleri")),
        sa.UniqueConstraint("anahtar", name=op.f("uq_tesis_turleri_anahtar")),
    )
    op.create_geospatial_table(
        "ilceler",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("il_id", sa.SmallInteger(), nullable=False),
        sa.Column("ad", sa.Text(), nullable=False),
        sa.Column(
            "alternatif_adlar",
            sa.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("diyanet_ilce_kimligi", sa.Text(), nullable=True),
        sa.Column(
            "sinir",
            Geometry(
                geometry_type="MULTIPOLYGON",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeomFromEWKT",
                name="geometry",
            ),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(["il_id"], ["iller.id"], name=op.f("fk_ilceler_il_id_iller")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ilceler")),
        sa.UniqueConstraint("il_id", "ad", name=op.f("uq_ilceler_il_id_ad")),
    )
    op.create_geospatial_index(
        op.f("ix_ilceler_sinir"),
        "ilceler",
        ["sinir"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_table(
        "oturumlar",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("kullanici_id", sa.UUID(), nullable=False),
        sa.Column("token_ozeti", sa.Text(), nullable=False),
        sa.Column("aile_kimligi", sa.UUID(), nullable=False),
        sa.Column("istemci_turu", sa.Text(), nullable=False),
        sa.Column("gecerlilik_bitisi", sa.DateTime(timezone=True), nullable=False),
        sa.Column("son_kullanim_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("iptal_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "istemci_turu IN ('mobil', 'yonetim')", name=op.f("ck_oturumlar_istemci_turu_gecerli")
        ),
        sa.ForeignKeyConstraint(
            ["kullanici_id"],
            ["kullanicilar.id"],
            name=op.f("fk_oturumlar_kullanici_id_kullanicilar"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_oturumlar")),
        sa.UniqueConstraint("token_ozeti", name=op.f("uq_oturumlar_token_ozeti")),
    )
    op.create_index(op.f("ix_oturumlar_aile_kimligi"), "oturumlar", ["aile_kimligi"], unique=False)
    op.create_index(op.f("ix_oturumlar_kullanici_id"), "oturumlar", ["kullanici_id"], unique=False)
    op.create_table(
        "senkronizasyon_calismalari",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("kaynak", sa.Text(), nullable=False),
        sa.Column(
            "baslangic", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("bitis", sa.DateTime(timezone=True), nullable=True),
        sa.Column("durum", sa.Text(), server_default=sa.text("'calisiyor'"), nullable=False),
        sa.Column(
            "parametreler",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("eklenen", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("guncellenen", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("degismeyen", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("atlanan", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("hatali", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("cakisan", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("baslatan_id", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "durum IN ('calisiyor', 'tamamlandi', 'basarisiz')",
            name=op.f("ck_senkronizasyon_calismalari_durum_gecerli"),
        ),
        sa.CheckConstraint(
            "kaynak IN ('diyanet_harezmi', 'metromescit')",
            name=op.f("ck_senkronizasyon_calismalari_kaynak_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["baslatan_id"],
            ["kullanicilar.id"],
            name=op.f("fk_senkronizasyon_calismalari_baslatan_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_senkronizasyon_calismalari")),
    )
    op.create_index(
        op.f("ix_senkronizasyon_calismalari_kaynak_baslangic"),
        "senkronizasyon_calismalari",
        ["kaynak", "baslangic"],
        unique=False,
    )
    op.create_geospatial_table(
        "konumlar",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("ad", sa.Text(), nullable=False),
        sa.Column("ibadet_yeri_turu", sa.Text(), nullable=False),
        sa.Column("tesis_turu_id", sa.SmallInteger(), nullable=False),
        sa.Column("bina_adi", sa.Text(), nullable=True),
        sa.Column("kat", sa.Text(), nullable=True),
        sa.Column("tarif", sa.Text(), nullable=True),
        sa.Column("aciklama", sa.Text(), nullable=True),
        sa.Column("il_id", sa.SmallInteger(), nullable=False),
        sa.Column("ilce_id", sa.UUID(), nullable=False),
        sa.Column("mahalle", sa.Text(), nullable=True),
        sa.Column("adres", sa.Text(), nullable=True),
        sa.Column(
            "geom",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column("koordinat_durumu", sa.Text(), server_default=sa.text("'yok'"), nullable=False),
        sa.Column("koordinat_yontemi", sa.Text(), nullable=True),
        sa.Column("kaynak", sa.Text(), nullable=False),
        sa.Column(
            "dogrulama_durumu", sa.Text(), server_default=sa.text("'dogrulanmadi'"), nullable=False
        ),
        sa.Column("durum", sa.Text(), server_default=sa.text("'aktif'"), nullable=False),
        sa.Column("birlestirildigi_konum_id", sa.UUID(), nullable=True),
        sa.Column(
            "kilitli_alanlar",
            sa.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column(
            "arama_metni",
            sa.Text(),
            sa.Computed(
                "tr_normalize(coalesce(ad, '') || ' ' || coalesce(bina_adi, '') || ' ' || coalesce(mahalle, '') || ' ' || coalesce(adres, ''))",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.Column("olusturan_id", sa.UUID(), nullable=True),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "guncellenme_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "dogrulama_durumu IN ('dogrulanmadi', 'dogrulandi')",
            name=op.f("ck_konumlar_dogrulama_durumu_gecerli"),
        ),
        sa.CheckConstraint(
            "durum IN ('aktif', 'kalici_kapali', 'birlestirildi', 'kaldirildi')",
            name=op.f("ck_konumlar_durum_gecerli"),
        ),
        sa.CheckConstraint(
            "ibadet_yeri_turu IN ('cami', 'mescit')",
            name=op.f("ck_konumlar_ibadet_yeri_turu_gecerli"),
        ),
        sa.CheckConstraint(
            "kaynak IN ('diyanet_harezmi', 'metromescit', 'kullanici', 'yonetici')",
            name=op.f("ck_konumlar_kaynak_gecerli"),
        ),
        sa.CheckConstraint(
            "koordinat_durumu <> 'dogrulandi' OR geom IS NOT NULL",
            name=op.f("ck_konumlar_dogrulanmis_koordinat_dolu"),
        ),
        sa.CheckConstraint(
            "koordinat_durumu IN ('dogrulandi', 'dogrulanmadi', 'yok')",
            name=op.f("ck_konumlar_koordinat_durumu_gecerli"),
        ),
        sa.CheckConstraint(
            "koordinat_yontemi IN ('kullanici_gps', 'yonetici', 'kaynak', 'osm_eslesme', 'geokod')",
            name=op.f("ck_konumlar_koordinat_yontemi_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["birlestirildigi_konum_id"],
            ["konumlar.id"],
            name=op.f("fk_konumlar_birlestirildigi_konum_id_konumlar"),
        ),
        sa.ForeignKeyConstraint(["il_id"], ["iller.id"], name=op.f("fk_konumlar_il_id_iller")),
        sa.ForeignKeyConstraint(
            ["ilce_id"], ["ilceler.id"], name=op.f("fk_konumlar_ilce_id_ilceler")
        ),
        sa.ForeignKeyConstraint(
            ["olusturan_id"],
            ["kullanicilar.id"],
            name=op.f("fk_konumlar_olusturan_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["tesis_turu_id"],
            ["tesis_turleri.id"],
            name=op.f("fk_konumlar_tesis_turu_id_tesis_turleri"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_konumlar")),
    )
    op.create_index(
        "ix_konumlar_arama_metni_trgm",
        "konumlar",
        ["arama_metni"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"arama_metni": "gin_trgm_ops"},
    )
    op.create_index(op.f("ix_konumlar_durum"), "konumlar", ["durum"], unique=False)
    op.create_geospatial_index(
        "ix_konumlar_geom",
        "konumlar",
        ["geom"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_geospatial_index(
        "ix_konumlar_geom_herkese_acik",
        "konumlar",
        ["geom"],
        unique=False,
        postgresql_using="gist",
        postgresql_where=sa.text(
            "durum = 'aktif' AND dogrulama_durumu = 'dogrulandi' AND koordinat_durumu = 'dogrulandi' AND geom IS NOT NULL"
        ),
        postgresql_ops={},
    )
    op.create_index(op.f("ix_konumlar_il_id"), "konumlar", ["il_id"], unique=False)
    op.create_index(op.f("ix_konumlar_ilce_id"), "konumlar", ["ilce_id"], unique=False)
    op.create_table(
        "namaz_vakti_onbellegi",
        sa.Column("ilce_id", sa.UUID(), nullable=False),
        sa.Column("tarih", sa.Date(), nullable=False),
        sa.Column("kaynak", sa.Text(), nullable=False),
        sa.Column("vakitler", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "alinma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ilce_id"],
            ["ilceler.id"],
            name=op.f("fk_namaz_vakti_onbellegi_ilce_id_ilceler"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "ilce_id", "tarih", "kaynak", name=op.f("pk_namaz_vakti_onbellegi")
        ),
    )
    op.create_table(
        "senkronizasyon_sorunlari",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("calisma_id", sa.UUID(), nullable=False),
        sa.Column("dis_kimlik", sa.Text(), nullable=True),
        sa.Column("sorun_turu", sa.Text(), nullable=False),
        sa.Column(
            "ayrinti",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("cozuldu_mu", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("cozen_id", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "sorun_turu IN ('dogrulama_hatasi', 'cakisma', 'olasi_cift', 'koordinat_yok', 'kaynakta_kayboldu')",
            name=op.f("ck_senkronizasyon_sorunlari_sorun_turu_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["calisma_id"],
            ["senkronizasyon_calismalari.id"],
            name=op.f("fk_senkronizasyon_sorunlari_calisma_id_senkronizasyon_calismalari"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["cozen_id"],
            ["kullanicilar.id"],
            name=op.f("fk_senkronizasyon_sorunlari_cozen_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_senkronizasyon_sorunlari")),
    )
    op.create_index(
        "ix_senkronizasyon_sorunlari_acik",
        "senkronizasyon_sorunlari",
        ["sorun_turu"],
        unique=False,
        postgresql_where=sa.text("NOT cozuldu_mu"),
    )
    op.create_index(
        op.f("ix_senkronizasyon_sorunlari_calisma_id"),
        "senkronizasyon_sorunlari",
        ["calisma_id"],
        unique=False,
    )
    op.create_table(
        "dis_kaynak_kayitlari",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("kaynak", sa.Text(), nullable=False),
        sa.Column("dis_kimlik", sa.Text(), nullable=False),
        sa.Column("konum_id", sa.UUID(), nullable=True),
        sa.Column("ham_veri", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("normalize_veri", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("icerik_ozeti", sa.Text(), nullable=False),
        sa.Column(
            "ilk_gorulme",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "son_gorulme",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("kaynakta_var_mi", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("son_calisma_id", sa.UUID(), nullable=True),
        sa.CheckConstraint(
            "kaynak IN ('diyanet_harezmi', 'metromescit')",
            name=op.f("ck_dis_kaynak_kayitlari_kaynak_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["konum_id"],
            ["konumlar.id"],
            name=op.f("fk_dis_kaynak_kayitlari_konum_id_konumlar"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["son_calisma_id"],
            ["senkronizasyon_calismalari.id"],
            name=op.f("fk_dis_kaynak_kayitlari_son_calisma_id_senkronizasyon_calismalari"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dis_kaynak_kayitlari")),
        sa.UniqueConstraint(
            "kaynak", "dis_kimlik", name=op.f("uq_dis_kaynak_kayitlari_kaynak_dis_kimlik")
        ),
    )
    op.create_index(
        op.f("ix_dis_kaynak_kayitlari_konum_id"), "dis_kaynak_kayitlari", ["konum_id"], unique=False
    )
    op.create_geospatial_table(
        "konum_onerileri",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("oneren_id", sa.UUID(), nullable=True),
        sa.Column("oneri_turu", sa.Text(), nullable=False),
        sa.Column("hedef_konum_id", sa.UUID(), nullable=True),
        sa.Column("ad", sa.Text(), nullable=False),
        sa.Column("ibadet_yeri_turu", sa.Text(), nullable=False),
        sa.Column("tesis_turu_id", sa.SmallInteger(), nullable=False),
        sa.Column("il_id", sa.SmallInteger(), nullable=False),
        sa.Column("ilce_id", sa.UUID(), nullable=False),
        sa.Column("mahalle", sa.Text(), nullable=True),
        sa.Column("adres", sa.Text(), nullable=True),
        sa.Column("bina_adi", sa.Text(), nullable=True),
        sa.Column("kat", sa.Text(), nullable=True),
        sa.Column("tarif", sa.Text(), nullable=True),
        sa.Column("aciklama", sa.Text(), nullable=True),
        sa.Column(
            "geom",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
                nullable=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "ozellikler",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "olasi_cift_konum_idleri",
            sa.ARRAY(sa.UUID()),
            server_default=sa.text("'{}'::uuid[]"),
            nullable=False,
        ),
        sa.Column("durum", sa.Text(), server_default=sa.text("'beklemede'"), nullable=False),
        sa.Column("inceleyen_id", sa.UUID(), nullable=True),
        sa.Column("inceleme_notu", sa.Text(), nullable=True),
        sa.Column("inceleme_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sonuc_konum_id", sa.UUID(), nullable=True),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "cihaz_konumu",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column("cihaz_dogrulugu_m", sa.Float(), nullable=True),
        sa.Column("cihaz_olcum_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hedefe_uzaklik_m", sa.Float(), nullable=True),
        sa.Column(
            "sahte_konum_isareti", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("gps_sonucu", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "durum IN ('beklemede', 'inceleniyor', 'onaylandi', 'reddedildi', 'geri_cekildi')",
            name=op.f("ck_konum_onerileri_durum_gecerli"),
        ),
        sa.CheckConstraint(
            "gps_sonucu IN ('gecti', 'yetersiz_dogruluk', 'uzak', 'eski_olcum', 'istisna_talebi')",
            name=op.f("ck_konum_onerileri_gps_sonucu_gecerli"),
        ),
        sa.CheckConstraint(
            "ibadet_yeri_turu IN ('cami', 'mescit')",
            name=op.f("ck_konum_onerileri_ibadet_yeri_turu_gecerli"),
        ),
        sa.CheckConstraint(
            "oneri_turu <> 'duzeltme' OR hedef_konum_id IS NOT NULL",
            name=op.f("ck_konum_onerileri_duzeltmede_hedef_zorunlu"),
        ),
        sa.CheckConstraint(
            "oneri_turu IN ('yeni_konum', 'duzeltme')",
            name=op.f("ck_konum_onerileri_oneri_turu_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["hedef_konum_id"],
            ["konumlar.id"],
            name=op.f("fk_konum_onerileri_hedef_konum_id_konumlar"),
        ),
        sa.ForeignKeyConstraint(
            ["il_id"], ["iller.id"], name=op.f("fk_konum_onerileri_il_id_iller")
        ),
        sa.ForeignKeyConstraint(
            ["ilce_id"], ["ilceler.id"], name=op.f("fk_konum_onerileri_ilce_id_ilceler")
        ),
        sa.ForeignKeyConstraint(
            ["inceleyen_id"],
            ["kullanicilar.id"],
            name=op.f("fk_konum_onerileri_inceleyen_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["oneren_id"],
            ["kullanicilar.id"],
            name=op.f("fk_konum_onerileri_oneren_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["sonuc_konum_id"],
            ["konumlar.id"],
            name=op.f("fk_konum_onerileri_sonuc_konum_id_konumlar"),
        ),
        sa.ForeignKeyConstraint(
            ["tesis_turu_id"],
            ["tesis_turleri.id"],
            name=op.f("fk_konum_onerileri_tesis_turu_id_tesis_turleri"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_konum_onerileri")),
    )
    op.create_index(
        op.f("ix_konum_onerileri_durum_olusturulma_zamani"),
        "konum_onerileri",
        ["durum", "olusturulma_zamani"],
        unique=False,
    )
    op.create_geospatial_index(
        "ix_konum_onerileri_geom",
        "konum_onerileri",
        ["geom"],
        unique=False,
        postgresql_using="gist",
        postgresql_ops={},
    )
    op.create_index(
        op.f("ix_konum_onerileri_oneren_id"), "konum_onerileri", ["oneren_id"], unique=False
    )
    op.create_table(
        "konum_ozellik_degerleri",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("konum_id", sa.UUID(), nullable=False),
        sa.Column("ozellik_tanimi_id", sa.SmallInteger(), nullable=False),
        sa.Column("deger", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("kaynak", sa.Text(), nullable=False),
        sa.Column("dogrulandi_mi", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "guncellenme_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kaynak IN ('diyanet_harezmi', 'metromescit', 'kullanici', 'yonetici')",
            name=op.f("ck_konum_ozellik_degerleri_kaynak_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["konum_id"],
            ["konumlar.id"],
            name=op.f("fk_konum_ozellik_degerleri_konum_id_konumlar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["ozellik_tanimi_id"],
            ["ozellik_tanimlari.id"],
            name=op.f("fk_konum_ozellik_degerleri_ozellik_tanimi_id_ozellik_tanimlari"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_konum_ozellik_degerleri")),
        sa.UniqueConstraint(
            "konum_id",
            "ozellik_tanimi_id",
            name=op.f("uq_konum_ozellik_degerleri_konum_id_ozellik_tanimi_id"),
        ),
    )
    op.create_index(
        op.f("ix_konum_ozellik_degerleri_ozellik_tanimi_id_deger"),
        "konum_ozellik_degerleri",
        ["ozellik_tanimi_id", "deger"],
        unique=False,
    )
    op.create_table(
        "fotograflar",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("yukleyen_id", sa.UUID(), nullable=True),
        sa.Column("depolama_anahtari", sa.Text(), nullable=False),
        sa.Column("mime_turu", sa.Text(), nullable=False),
        sa.Column("genislik", sa.Integer(), nullable=False),
        sa.Column("yukseklik", sa.Integer(), nullable=False),
        sa.Column("boyut_bayt", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("amac", sa.Text(), nullable=False),
        sa.Column("fotograf_turu", sa.Text(), nullable=True),
        sa.Column("konum_id", sa.UUID(), nullable=True),
        sa.Column("oneri_id", sa.UUID(), nullable=True),
        sa.Column(
            "moderasyon_durumu", sa.Text(), server_default=sa.text("'gecici'"), nullable=False
        ),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("silinme_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("amac IN ('konum', 'kanit')", name=op.f("ck_fotograflar_amac_gecerli")),
        sa.CheckConstraint(
            "moderasyon_durumu IN ('gecici', 'beklemede', 'onaylandi', 'reddedildi')",
            name=op.f("ck_fotograflar_moderasyon_durumu_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["konum_id"],
            ["konumlar.id"],
            name=op.f("fk_fotograflar_konum_id_konumlar"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["oneri_id"],
            ["konum_onerileri.id"],
            name=op.f("fk_fotograflar_oneri_id_konum_onerileri"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["yukleyen_id"],
            ["kullanicilar.id"],
            name=op.f("fk_fotograflar_yukleyen_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_fotograflar")),
        sa.UniqueConstraint("depolama_anahtari", name=op.f("uq_fotograflar_depolama_anahtari")),
    )
    op.create_index(
        "ix_fotograflar_gecici",
        "fotograflar",
        ["olusturulma_zamani"],
        unique=False,
        postgresql_where=sa.text("moderasyon_durumu = 'gecici'"),
    )
    op.create_index(op.f("ix_fotograflar_konum_id"), "fotograflar", ["konum_id"], unique=False)
    op.create_index(op.f("ix_fotograflar_oneri_id"), "fotograflar", ["oneri_id"], unique=False)
    op.create_index(
        op.f("ix_fotograflar_yukleyen_id"), "fotograflar", ["yukleyen_id"], unique=False
    )
    op.create_geospatial_table(
        "konum_raporlari",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("konum_id", sa.UUID(), nullable=False),
        sa.Column("raporlayan_id", sa.UUID(), nullable=True),
        sa.Column("rapor_turu", sa.Text(), nullable=False),
        sa.Column("aciklama", sa.Text(), nullable=False),
        sa.Column("kanit_fotograf_id", sa.UUID(), nullable=False),
        sa.Column("durum", sa.Text(), server_default=sa.text("'beklemede'"), nullable=False),
        sa.Column("inceleyen_id", sa.UUID(), nullable=True),
        sa.Column("inceleme_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cozum_notu", sa.Text(), nullable=True),
        sa.Column(
            "olusturulma_zamani",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "cihaz_konumu",
            Geography(
                geometry_type="POINT",
                srid=4326,
                dimension=2,
                spatial_index=False,
                from_text="ST_GeogFromText",
                name="geography",
            ),
            nullable=True,
        ),
        sa.Column("cihaz_dogrulugu_m", sa.Float(), nullable=True),
        sa.Column("cihaz_olcum_zamani", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hedefe_uzaklik_m", sa.Float(), nullable=True),
        sa.Column(
            "sahte_konum_isareti", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("gps_sonucu", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "durum IN ('beklemede', 'inceleniyor', 'onaylandi', 'reddedildi', 'cozuldu')",
            name=op.f("ck_konum_raporlari_durum_gecerli"),
        ),
        sa.CheckConstraint(
            "gps_sonucu IN ('gecti', 'yetersiz_dogruluk', 'uzak', 'eski_olcum', 'istisna_talebi')",
            name=op.f("ck_konum_raporlari_gps_sonucu_gecerli"),
        ),
        sa.CheckConstraint(
            "rapor_turu IN ('konum_yok', 'kalici_kapali', 'yanlis_koordinat', 'yanlis_bilgi', 'cift_kayit', 'diger')",
            name=op.f("ck_konum_raporlari_rapor_turu_gecerli"),
        ),
        sa.ForeignKeyConstraint(
            ["inceleyen_id"],
            ["kullanicilar.id"],
            name=op.f("fk_konum_raporlari_inceleyen_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["kanit_fotograf_id"],
            ["fotograflar.id"],
            name=op.f("fk_konum_raporlari_kanit_fotograf_id_fotograflar"),
        ),
        sa.ForeignKeyConstraint(
            ["konum_id"], ["konumlar.id"], name=op.f("fk_konum_raporlari_konum_id_konumlar")
        ),
        sa.ForeignKeyConstraint(
            ["raporlayan_id"],
            ["kullanicilar.id"],
            name=op.f("fk_konum_raporlari_raporlayan_id_kullanicilar"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_konum_raporlari")),
    )
    op.create_index(
        op.f("ix_konum_raporlari_durum_olusturulma_zamani"),
        "konum_raporlari",
        ["durum", "olusturulma_zamani"],
        unique=False,
    )
    op.create_index(
        op.f("ix_konum_raporlari_konum_id"), "konum_raporlari", ["konum_id"], unique=False
    )
    op.create_index(
        op.f("ix_konum_raporlari_raporlayan_id"), "konum_raporlari", ["raporlayan_id"], unique=False
    )
    op.create_index(
        "uq_konum_raporlari_acik_rapor",
        "konum_raporlari",
        ["raporlayan_id", "konum_id"],
        unique=True,
        postgresql_where=sa.text("durum IN ('beklemede', 'inceleniyor')"),
    )
    op.execute(DENETIM_KORUMASI_SQL)


def downgrade() -> None:
    op.execute("DROP TRIGGER denetim_kayitlari_bosaltma_yasak ON denetim_kayitlari")
    op.execute("DROP TRIGGER denetim_kayitlari_guncelleme_silme_yasak ON denetim_kayitlari")
    op.execute("DROP FUNCTION denetim_kaydi_degistirilemez()")
    op.drop_index(
        "uq_konum_raporlari_acik_rapor",
        table_name="konum_raporlari",
        postgresql_where=sa.text("durum IN ('beklemede', 'inceleniyor')"),
    )
    op.drop_index(op.f("ix_konum_raporlari_raporlayan_id"), table_name="konum_raporlari")
    op.drop_index(op.f("ix_konum_raporlari_konum_id"), table_name="konum_raporlari")
    op.drop_index(op.f("ix_konum_raporlari_durum_olusturulma_zamani"), table_name="konum_raporlari")
    op.drop_geospatial_table("konum_raporlari")
    op.drop_index(op.f("ix_fotograflar_yukleyen_id"), table_name="fotograflar")
    op.drop_index(op.f("ix_fotograflar_oneri_id"), table_name="fotograflar")
    op.drop_index(op.f("ix_fotograflar_konum_id"), table_name="fotograflar")
    op.drop_index(
        "ix_fotograflar_gecici",
        table_name="fotograflar",
        postgresql_where=sa.text("moderasyon_durumu = 'gecici'"),
    )
    op.drop_table("fotograflar")
    op.drop_index(
        op.f("ix_konum_ozellik_degerleri_ozellik_tanimi_id_deger"),
        table_name="konum_ozellik_degerleri",
    )
    op.drop_table("konum_ozellik_degerleri")
    op.drop_index(op.f("ix_konum_onerileri_oneren_id"), table_name="konum_onerileri")
    op.drop_geospatial_index(
        "ix_konum_onerileri_geom",
        table_name="konum_onerileri",
        postgresql_using="gist",
        column_name="geom",
    )
    op.drop_index(op.f("ix_konum_onerileri_durum_olusturulma_zamani"), table_name="konum_onerileri")
    op.drop_geospatial_table("konum_onerileri")
    op.drop_index(op.f("ix_dis_kaynak_kayitlari_konum_id"), table_name="dis_kaynak_kayitlari")
    op.drop_table("dis_kaynak_kayitlari")
    op.drop_index(
        op.f("ix_senkronizasyon_sorunlari_calisma_id"), table_name="senkronizasyon_sorunlari"
    )
    op.drop_index(
        "ix_senkronizasyon_sorunlari_acik",
        table_name="senkronizasyon_sorunlari",
        postgresql_where=sa.text("NOT cozuldu_mu"),
    )
    op.drop_table("senkronizasyon_sorunlari")
    op.drop_table("namaz_vakti_onbellegi")
    op.drop_index(op.f("ix_konumlar_ilce_id"), table_name="konumlar")
    op.drop_index(op.f("ix_konumlar_il_id"), table_name="konumlar")
    op.drop_geospatial_index(
        "ix_konumlar_geom_herkese_acik",
        table_name="konumlar",
        postgresql_using="gist",
        postgresql_where=sa.text(
            "durum = 'aktif' AND dogrulama_durumu = 'dogrulandi' AND koordinat_durumu = 'dogrulandi' AND geom IS NOT NULL"
        ),
        column_name="geom",
    )
    op.drop_geospatial_index(
        "ix_konumlar_geom", table_name="konumlar", postgresql_using="gist", column_name="geom"
    )
    op.drop_index(op.f("ix_konumlar_durum"), table_name="konumlar")
    op.drop_index(
        "ix_konumlar_arama_metni_trgm",
        table_name="konumlar",
        postgresql_using="gin",
        postgresql_ops={"arama_metni": "gin_trgm_ops"},
    )
    op.drop_geospatial_table("konumlar")
    op.drop_index(
        op.f("ix_senkronizasyon_calismalari_kaynak_baslangic"),
        table_name="senkronizasyon_calismalari",
    )
    op.drop_table("senkronizasyon_calismalari")
    op.drop_index(op.f("ix_oturumlar_kullanici_id"), table_name="oturumlar")
    op.drop_index(op.f("ix_oturumlar_aile_kimligi"), table_name="oturumlar")
    op.drop_table("oturumlar")
    op.drop_geospatial_index(
        op.f("ix_ilceler_sinir"), table_name="ilceler", postgresql_using="gist", column_name="sinir"
    )
    op.drop_geospatial_table("ilceler")
    op.drop_table("tesis_turleri")
    op.drop_table("ozellik_tanimlari")
    op.drop_table("kullanicilar")
    op.drop_geospatial_index(
        op.f("ix_iller_sinir"), table_name="iller", postgresql_using="gist", column_name="sinir"
    )
    op.drop_geospatial_table("iller")
    op.drop_index(op.f("ix_denetim_kayitlari_yapan_id_zaman"), table_name="denetim_kayitlari")
    op.drop_index(
        op.f("ix_denetim_kayitlari_varlik_turu_varlik_id_zaman"), table_name="denetim_kayitlari"
    )
    op.drop_table("denetim_kayitlari")
    op.execute("DROP FUNCTION tr_normalize(text)")
    # Eklentiler bilinçli olarak kaldırılmaz: Docker imajında postgis'e bağlı başka eklentiler var
