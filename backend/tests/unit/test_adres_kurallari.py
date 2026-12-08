import pytest

from app.services.adres_kurallari import YakinCami, adres_karari
from app.services.eslestirme_kurallari import kapsama_benzerligi, yer_kelimeleri


def _c(kimlik: str, ad: str, mesafe: float) -> YakinCami:
    return YakinCami(kimlik, ad, 41.0, 29.0, mesafe)


def test_kapi_duzeyi_ve_yakinda_ayni_adli_cami_80() -> None:
    karar = adres_karari("Deneme Camii", "ev", 41.1, 29.1, [_c("o1", "Deneme Cami", 40)])
    assert karar is not None
    assert (karar.guven, karar.yontem, karar.osm_kimligi) == (80, "osm_eslesme", "o1")
    assert (karar.enlem, karar.boylam) == (41.0, 29.0)  # koordinat OSM camisinden


def test_sokak_duzeyi_75_ve_genis_yaricap() -> None:
    karar = adres_karari("Deneme Camii", "yol", 41.1, 29.1, [_c("o1", "Deneme Camii", 250)])
    assert karar is not None and karar.guven == 75


def test_yaricap_disindaki_cami_sayilmaz() -> None:
    karar = adres_karari("Deneme Camii", "ev", 41.1, 29.1, [_c("o1", "Deneme Camii", 200)])
    assert karar is not None
    assert (karar.guven, karar.yontem) == (50, "geokod")
    assert (karar.enlem, karar.boylam) == (41.1, 29.1)


def test_yakinda_tek_ama_adi_farkli_cami_yayin_esiginin_altinda() -> None:
    karar = adres_karari("Deneme Camii", "ev", 41.1, 29.1, [_c("o1", "Tamamen Başka", 30)])
    assert karar is not None and karar.guven == 60


def test_esit_benzerlikte_iki_cami_belirsiz() -> None:
    karar = adres_karari(
        "Merkez Camii",
        "ev",
        41.1,
        29.1,
        [_c("o1", "Merkez Camii", 30), _c("o2", "Merkez Cami", 90)],
    )
    assert karar is None


def test_yalnizca_sokak_bulunduysa_dusuk_guven() -> None:
    karar = adres_karari("Deneme Camii", "yol", 41.1, 29.1, [])
    assert karar is not None and (karar.guven, karar.yontem) == (30, "geokod")


def test_mahalle_duzeyi_kullanilmaz() -> None:
    assert adres_karari("Deneme Camii", "mahalle", 41.1, 29.1, []) is None


@pytest.mark.parametrize(
    ("ad1", "ad2", "beklenen"),
    [
        ("Örnek Deneme Paşa Camii", "Örnek Camii", 1.0),  # kısa ad uzunun içinde
        ("Deneme Hoca Camii", "Yukarı Tepe Deneme Hoca Cami", 1.0),
        ("Hz. Deneme Camii", "Mosque Deneme Cami", 1.0),  # unvan / İngilizce tür atılır
        ("Örnek Denemeevler Camii", "Denemeevler Camii", 1.0),
        ("Örnek Deneme Evler Camii", "Denemeevler Camii", 1.0),  # bitişik yazım
        ("Denemeci Mustafapaşa Camii", "Denemeci Mustafa Paşa Camii (Pendik)", 1.0),
        ("Örnek Alaaddin Camii", "Örnek Alaattin Cami", 1.0),  # yazım farkı
        ("Merkez Camii", "Deneme Merkez Camii", 0.0),  # yalnızca genel kelime
        ("Yeni Camii", "Yeni Cami", 0.0),
        ("Deneme Camii", "Cami", 0.0),  # adsız OSM noktası
        ("Örnek Tepe Ulu Camii", "Örnek Kemal Han Camii", 0.5),  # "ulu" sayılmaz
        ("Dene Karaali Çavuş Camii", "Deneler Camii", 0.0),  # kelime parçası yetmez
        ("Ali Camii", "Kalıpçı Camii", 0.0),
        ("Tepe Örnek Mahallesi Kemal Camii", "Örnek Camii", 0.0),  # addaki mahalle öneki
    ],
)
def test_kapsama_benzerligi(ad1: str, ad2: str, beklenen: float) -> None:
    assert kapsama_benzerligi(ad1, ad2) == pytest.approx(beklenen)


def test_kapsama_ile_osm_camisi_bulunur() -> None:
    karar = adres_karari("Deneme Paşa Camii", "yol", 41.1, 29.1, [_c("o1", "Deneme Camii", 120)])
    assert karar is not None
    assert (karar.yontem, karar.guven, karar.osm_kimligi) == ("osm_eslesme", 75, "o1")


def test_mahalle_adi_ayirt_edici_sayilmaz() -> None:
    yer = yer_kelimeleri("Örnek Mahallesi", "Pendik")
    assert kapsama_benzerligi("Örnek Ömer Hekim Camii", "Örnek Merkez Camii", yer) == 0.0
    assert kapsama_benzerligi("Pendik Şifa Camii", "Şifa Cami", yer) == 1.0
    karar = adres_karari(
        "Örnek Ömer Hekim Camii", "yol", 41.1, 29.1, [_c("o1", "Örnek Merkez Camii", 90)], yer
    )
    assert karar is not None and karar.yontem == "geokod"
