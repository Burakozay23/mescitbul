"""Veritabanı seviyesindeki kuralların testleri: Türkçe normalleştirme, tohum verisi,
denetim kaydı koruması, görünürlük ve kısıtlar."""

import pytest
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError

pytestmark = pytest.mark.entegrasyon


@pytest.mark.parametrize(
    ("girdi", "beklenen"),
    [
        ("İSTANBUL Kadıköy", "istanbul kadikoy"),  # development-plan.md kabul ölçütü
        ("KADIKÖY", "kadikoy"),
        ("kadikoy", "kadikoy"),
        ("IŞIK", "isik"),  # Türkçe I → ı → i
        ("ERTUĞRULGAZİ MH.MERKEZ C.", "ertugrulgazi mh.merkez c."),
        ("  Çekmeköy   Ümraniye  ", "cekmekoy umraniye"),
        ("İstanbul", "istanbul"),  # ayrık yazılmış İ (I + birleşik nokta)
        ("i̇stanbul", "istanbul"),  # başka sistemlerin küçülttüğü İ
        ("Şile", "sile"),
    ],
)
def test_tr_normalize(motor: Engine, girdi: str, beklenen: str) -> None:
    with motor.connect() as b:
        assert b.execute(text("SELECT tr_normalize(:g)"), {"g": girdi}).scalar_one() == beklenen


def test_tohum_verisi(motor: Engine) -> None:
    with motor.connect() as b:
        assert b.execute(text("SELECT count(*) FROM iller")).scalar_one() == 81
        assert b.execute(text("SELECT ad FROM iller WHERE id = 34")).scalar_one() == "İstanbul"
        assert b.execute(text("SELECT count(*) FROM ilceler WHERE il_id = 34")).scalar_one() == 39
        assert b.execute(
            text("SELECT alternatif_adlar FROM ilceler WHERE ad = 'Eyüpsultan'")
        ).scalar_one() == ["Eyüp"]
        anahtarlar = set(b.execute(text("SELECT anahtar FROM ozellik_tanimlari")).scalars())
        assert {"kadinlar_bolumu", "engelli_abdesthanesi", "abdesthane"} <= anahtarlar
        assert len(anahtarlar) == 10


def _ornek_konum(b: Connection, **alanlar: str | None) -> str:
    varsayilan: dict[str, str | None] = {
        "ad": "TURGUTPAŞA C.",
        "adres": "Sapan Bağları Mahallesi Hudut Cadde No: 61 Pendik / İstanbul",
        "kaynak": "diyanet_harezmi",
        "koordinat_durumu": "yok",
        "geom": None,
    }
    varsayilan.update(alanlar)
    return str(
        b.execute(
            text(
                """
                INSERT INTO konumlar (ad, adres, ibadet_yeri_turu, tesis_turu_id, il_id, ilce_id,
                                      kaynak, koordinat_durumu, geom)
                VALUES (:ad, :adres, 'cami',
                        (SELECT id FROM tesis_turleri WHERE anahtar = 'bagimsiz_cami'),
                        34, (SELECT id FROM ilceler WHERE il_id = 34 AND ad = 'Pendik'),
                        :kaynak, :koordinat_durumu,
                        CASE WHEN CAST(:geom AS text) IS NULL THEN NULL
                             ELSE ST_GeogFromText(CAST(:geom AS text)) END)
                RETURNING id
                """
            ),
            varsayilan,
        ).scalar_one()
    )


def test_arama_metni_otomatik_ve_turkce_duyarsiz(motor: Engine) -> None:
    with motor.connect() as b:
        islem = b.begin()
        try:
            _ornek_konum(b)
            arama_metni = b.execute(text("SELECT arama_metni FROM konumlar")).scalar_one()
            assert arama_metni.startswith("turgutpasa c. ")
            # Kullanıcı Türkçe karakter kullanmadan ve hatalı yazsa da bulunmalı (trigram)
            bulunan = (
                b.execute(
                    text("SELECT ad FROM konumlar WHERE arama_metni % tr_normalize(:q)"),
                    {"q": "Turgut Paşa Cami Hudut Cadde Pendik"},
                )
                .scalars()
                .all()
            )
            assert bulunan == ["TURGUTPAŞA C."]
        finally:
            islem.rollback()


def test_dogrulanmis_koordinat_bos_olamaz(motor: Engine) -> None:
    with motor.connect() as b, b.begin(), pytest.raises(IntegrityError):
        _ornek_konum(b, koordinat_durumu="dogrulandi", geom=None)


def test_gecersiz_durum_degeri_reddedilir(motor: Engine) -> None:
    with motor.connect() as b, b.begin(), pytest.raises(IntegrityError):
        _ornek_konum(b, kaynak="bilinmeyen_kaynak")


def test_denetim_kaydi_guncellenemez_ve_silinemez(motor: Engine) -> None:
    with motor.connect() as b:
        with b.begin():
            b.execute(
                text(
                    "INSERT INTO denetim_kayitlari (eylem, varlik_turu, varlik_id) "
                    "VALUES ('test', 'konum', '1')"
                )
            )
        for sorgu in (
            "UPDATE denetim_kayitlari SET eylem = 'degisti'",
            "DELETE FROM denetim_kayitlari",
            "TRUNCATE denetim_kayitlari",
        ):
            with pytest.raises(DBAPIError, match="yalnizca eklenebilir"), b.begin():
                b.execute(text(sorgu))


def test_yakinlik_sorgusu_metre_cinsinden(motor: Engine) -> None:
    """geography tipi mesafeyi metre cinsinden verir (PostGIS doğru kurulmuş mu?)."""
    with motor.connect() as b:
        # Pendik Merkez Camii civarı iki nokta, yaklaşık 111 m kuzey-güney arası
        mesafe = b.execute(
            text(
                "SELECT ST_Distance(ST_GeogFromText('POINT(29.2333 40.8750)'), "
                "ST_GeogFromText('POINT(29.2333 40.8760)'))"
            )
        ).scalar_one()
        assert 110 < mesafe < 112
