import pytest

from app.integrations.cami_listesi.adres import AdresParcalari, adres_parcala


@pytest.mark.parametrize(
    ("adres", "ilce", "beklenen"),
    [
        (
            "Örnek Mahallesi Deneme Sokak No: 10 /1 Pendik / İstanbul",
            "Pendik",
            AdresParcalari("Örnek", "Deneme Sokak", "Deneme Sokağı", "10"),
        ),
        (
            "Örnek Mahallesi Yeni Deneme Cadde No: 98 A Pendik / İstanbul",
            "Pendik",
            AdresParcalari("Örnek", "Yeni Deneme Cadde", "Yeni Deneme Caddesi", "98"),
        ),
        (
            "Örnek Mahallesi Uzun Deneme Bulvar No: 113 Fatih / İstanbul",
            "Fatih",
            AdresParcalari("Örnek", "Uzun Deneme Bulvar", "Uzun Deneme Bulvarı", "113"),
        ),
        (
            "Örnek Mahallesi Deneme Sokak No.:6 Sancaktepe / İSTANBUL",
            "Sancaktepe",
            AdresParcalari("Örnek", "Deneme Sokak", "Deneme Sokağı", "6"),
        ),
        (
            "Örnek Mahallesi Deneme Sokak Üsküdar / İstanbul",  # kapı numarası yok
            "Üsküdar",
            AdresParcalari("Örnek", "Deneme Sokak", "Deneme Sokağı", None),
        ),
        (
            "Deneme Yolu No: 4 Şile / İstanbul",  # mahalle yok, ek dönüştürülmez
            "Şile",
            AdresParcalari(None, "Deneme Yolu", "Deneme Yolu", "4"),
        ),
    ],
)
def test_adres_parcala(adres: str, ilce: str, beklenen: AdresParcalari) -> None:
    assert adres_parcala(adres, ilce) == beklenen


def test_bos_yol() -> None:
    sonuc = adres_parcala("Örnek Mahallesi No: 3 Pendik / İstanbul", "Pendik")
    assert (sonuc.mahalle, sonuc.yol, sonuc.kapi_no) == ("Örnek", None, "3")
