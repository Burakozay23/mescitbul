"""Tohum verisi: 81 il, İstanbul ilçeleri, tesis türleri ve özellik tanımları.

Diğer illerin ilçeleri, o iller kapsama alındığında ayrı bir göçle eklenir.
İlçe sınır geometrileri (OSM) Phase 2'de ayrıca yüklenecek; şimdilik NULL.

Revizyon: 0002
Önceki: 0001
Oluşturulma: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Plaka kodu sırasıyla. Adlar Diyanet verisindeki yazımla aynı tutulur.
ILLER: list[tuple[int, str]] = [
    (1, "Adana"),
    (2, "Adıyaman"),
    (3, "Afyonkarahisar"),
    (4, "Ağrı"),
    (5, "Amasya"),
    (6, "Ankara"),
    (7, "Antalya"),
    (8, "Artvin"),
    (9, "Aydın"),
    (10, "Balıkesir"),
    (11, "Bilecik"),
    (12, "Bingöl"),
    (13, "Bitlis"),
    (14, "Bolu"),
    (15, "Burdur"),
    (16, "Bursa"),
    (17, "Çanakkale"),
    (18, "Çankırı"),
    (19, "Çorum"),
    (20, "Denizli"),
    (21, "Diyarbakır"),
    (22, "Edirne"),
    (23, "Elazığ"),
    (24, "Erzincan"),
    (25, "Erzurum"),
    (26, "Eskişehir"),
    (27, "Gaziantep"),
    (28, "Giresun"),
    (29, "Gümüşhane"),
    (30, "Hakkari"),
    (31, "Hatay"),
    (32, "Isparta"),
    (33, "Mersin"),
    (34, "İstanbul"),
    (35, "İzmir"),
    (36, "Kars"),
    (37, "Kastamonu"),
    (38, "Kayseri"),
    (39, "Kırklareli"),
    (40, "Kırşehir"),
    (41, "Kocaeli"),
    (42, "Konya"),
    (43, "Kütahya"),
    (44, "Malatya"),
    (45, "Manisa"),
    (46, "Kahramanmaraş"),
    (47, "Mardin"),
    (48, "Muğla"),
    (49, "Muş"),
    (50, "Nevşehir"),
    (51, "Niğde"),
    (52, "Ordu"),
    (53, "Rize"),
    (54, "Sakarya"),
    (55, "Samsun"),
    (56, "Siirt"),
    (57, "Sinop"),
    (58, "Sivas"),
    (59, "Tekirdağ"),
    (60, "Tokat"),
    (61, "Trabzon"),
    (62, "Tunceli"),
    (63, "Şanlıurfa"),
    (64, "Uşak"),
    (65, "Van"),
    (66, "Yozgat"),
    (67, "Zonguldak"),
    (68, "Aksaray"),
    (69, "Bayburt"),
    (70, "Karaman"),
    (71, "Kırıkkale"),
    (72, "Batman"),
    (73, "Şırnak"),
    (74, "Bartın"),
    (75, "Ardahan"),
    (76, "Iğdır"),
    (77, "Yalova"),
    (78, "Karabük"),
    (79, "Kilis"),
    (80, "Osmaniye"),
    (81, "Düzce"),
]

ISTANBUL_PLAKA = 34

# (ad, alternatif adlar)
ISTANBUL_ILCELERI: list[tuple[str, list[str]]] = [
    ("Adalar", []),
    ("Arnavutköy", []),
    ("Ataşehir", []),
    ("Avcılar", []),
    ("Bağcılar", []),
    ("Bahçelievler", []),
    ("Bakırköy", []),
    ("Başakşehir", []),
    ("Bayrampaşa", []),
    ("Beşiktaş", []),
    ("Beykoz", []),
    ("Beylikdüzü", []),
    ("Beyoğlu", []),
    ("Büyükçekmece", []),
    ("Çatalca", []),
    ("Çekmeköy", []),
    ("Esenler", []),
    ("Esenyurt", []),
    ("Eyüpsultan", ["Eyüp"]),
    ("Fatih", []),
    ("Gaziosmanpaşa", []),
    ("Güngören", []),
    ("Kadıköy", []),
    ("Kağıthane", []),
    ("Kartal", []),
    ("Küçükçekmece", []),
    ("Maltepe", []),
    ("Pendik", []),
    ("Sancaktepe", []),
    ("Sarıyer", []),
    ("Silivri", []),
    ("Sultanbeyli", []),
    ("Sultangazi", []),
    ("Şile", []),
    ("Şişli", []),
    ("Tuzla", []),
    ("Ümraniye", []),
    ("Üsküdar", []),
    ("Zeytinburnu", []),
]

# (anahtar, etiket)
TESIS_TURLERI: list[tuple[str, str]] = [
    ("bagimsiz_cami", "Bağımsız cami"),
    ("avm", "Alışveriş merkezi"),
    ("metro_istasyonu", "Metro istasyonu"),
    ("marmaray_istasyonu", "Marmaray istasyonu"),
    ("kutuphane", "Kütüphane"),
    ("universite", "Üniversite"),
    ("hastane", "Hastane"),
    ("havalimani", "Havalimanı"),
    ("otogar", "Otogar"),
    ("park", "Park"),
    ("kamu_binasi", "Kamu binası"),
    ("sosyal_tesis", "Sosyal tesis"),
    ("diger", "Diğer"),
]

# (anahtar, etiket, açıklama, filtrelenebilir_mi)
# İlk dokuzu Diyanet tablosundaki sütunlardır; eşleme 28.11.2026'da doğrulandı
# (bkz. docs/data-source-analysis.md §1.0, app/integrations/diyanet/alan_eslemesi.json).
OZELLIKLER: list[tuple[str, str, str, bool]] = [
    ("kadinlar_bolumu", "Kadınlar için namaz alanı", "Kaynak: Diyanet", True),
    ("engelli_abdesthanesi", "Engelliler için abdest alma yeri", "Kaynak: Diyanet", True),
    ("engelli_tuvaleti", "Engelliler için tuvalet", "Kaynak: Diyanet", True),
    ("tekerlekli_sandalye_girisi", "Tekerlekli sandalye ile giriş", "Kaynak: Diyanet", True),
    ("isaret_dili_hutbe", "İşaret dili ile hutbe", "Kaynak: Diyanet", False),
    ("tarihi_cami", "Tarihi cami", "Kaynak: Diyanet", False),
    ("selatin_cami", "Selatin cami", "Kaynak: Diyanet", False),
    ("kuran_kursu", "Kur'an kursu", "Kaynak: Diyanet (faaliyet bilgisi, değişebilir)", False),
    (
        "sabah_namazi_bulusmasi",
        "Sabah namazı buluşması",
        "Kaynak: Diyanet (faaliyet bilgisi, değişebilir)",
        False,
    ),
    ("abdesthane", "Abdesthane", "Uygulama özelliği; AVM ve istasyon mescitleri için", True),
]


def upgrade() -> None:
    iller = sa.table("iller", sa.column("id", sa.SmallInteger), sa.column("ad", sa.Text))
    op.bulk_insert(iller, [{"id": i, "ad": ad} for i, ad in ILLER])

    ilceler = sa.table(
        "ilceler",
        sa.column("il_id", sa.SmallInteger),
        sa.column("ad", sa.Text),
        sa.column("alternatif_adlar", sa.ARRAY(sa.Text)),
    )
    op.bulk_insert(
        ilceler,
        [
            {"il_id": ISTANBUL_PLAKA, "ad": ad, "alternatif_adlar": alt}
            for ad, alt in ISTANBUL_ILCELERI
        ],
    )

    tesis_turleri = sa.table(
        "tesis_turleri",
        sa.column("anahtar", sa.Text),
        sa.column("etiket", sa.Text),
        sa.column("siralama", sa.Integer),
    )
    op.bulk_insert(
        tesis_turleri,
        [
            {"anahtar": a, "etiket": e, "siralama": (i + 1) * 10}
            for i, (a, e) in enumerate(TESIS_TURLERI)
        ],
    )

    ozellikler = sa.table(
        "ozellik_tanimlari",
        sa.column("anahtar", sa.Text),
        sa.column("etiket", sa.Text),
        sa.column("aciklama", sa.Text),
        sa.column("veri_tipi", sa.Text),
        sa.column("filtrelenebilir_mi", sa.Boolean),
        sa.column("siralama", sa.Integer),
    )
    op.bulk_insert(
        ozellikler,
        [
            {
                "anahtar": a,
                "etiket": e,
                "aciklama": acik,
                "veri_tipi": "evet_hayir",
                "filtrelenebilir_mi": f,
                "siralama": (i + 1) * 10,
            }
            for i, (a, e, acik, f) in enumerate(OZELLIKLER)
        ],
    )


def downgrade() -> None:
    op.execute("DELETE FROM ozellik_tanimlari")
    op.execute("DELETE FROM tesis_turleri")
    op.execute(f"DELETE FROM ilceler WHERE il_id = {ISTANBUL_PLAKA}")  # noqa: S608 — sabit tamsayı
    op.execute("DELETE FROM iller")
