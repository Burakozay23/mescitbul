import pytest

from app.core.metin import tr_baslik, tr_buyuk, tr_kucuk, tr_normalize


@pytest.mark.parametrize(
    ("girdi", "beklenen"),
    [
        ("İSTANBUL Kadıköy", "istanbul kadikoy"),
        ("KADIKÖY", "kadikoy"),
        ("IŞIK", "isik"),
        ("ERTUĞRULGAZİ MH.MERKEZ C.", "ertugrulgazi mh.merkez c."),
        ("  Çekmeköy   Ümraniye  ", "cekmekoy umraniye"),
        ("İstanbul", "istanbul"),  # ayrık yazılmış İ (I + birleşik nokta)
        ("i̇stanbul", "istanbul"),
        ("Şile", "sile"),
    ],
)
def test_tr_normalize(girdi: str, beklenen: str) -> None:
    assert tr_normalize(girdi) == beklenen


@pytest.mark.parametrize(
    ("girdi", "beklenen"),
    [
        ("IŞIK", "Işık"),
        ("istanbul", "İstanbul"),
        ("ÜSKÜDAR", "Üsküdar"),
        ("(KILLIYUSUF)", "(Kıllıyusuf)"),  # noktasız I → ı
        ("HZ.", "Hz."),
        ("123", "123"),
    ],
)
def test_tr_baslik(girdi: str, beklenen: str) -> None:
    assert tr_baslik(girdi) == beklenen


def test_tr_buyuk_kucuk() -> None:
    assert tr_buyuk("ılık iğne") == "ILIK İĞNE"
    assert tr_kucuk("ILIK İĞNE") == "ılık iğne"
