"""İstasyon eşleştirme kuralları (uydurma noktalarla)."""

import pytest

from app.core.cografya import mesafe_m
from app.services.istasyon_kurallari import (
    GUVEN_KISMI,
    GUVEN_TAM,
    IstasyonKarari,
    OsmIstasyonu,
    ad_eslesmesi,
    istasyon_karari,
    osm_istasyonu,
    osm_turleri,
)


def _ist(kimlik: str, ad: str, enlem: float, boylam: float, *turler: str) -> OsmIstasyonu:
    return OsmIstasyonu(kimlik, ad, enlem, boylam, frozenset(turler))


@pytest.mark.parametrize(
    ("etiketler", "beklenen"),
    [
        ({"station": "subway"}, {"metro"}),
        ({"subway": "yes", "train": "yes"}, {"metro", "marmaray"}),
        ({"train": "yes", "network": "Marmaray"}, {"marmaray"}),
        ({"network": "İstanbul Metrosu"}, {"metro"}),
        ({"network": "M11"}, {"metro"}),
        ({}, set()),
    ],
)
def test_osm_turleri(etiketler: dict[str, str], beklenen: set[str]) -> None:
    assert osm_turleri(etiketler) == frozenset(beklenen)


def test_funikuler_ve_adsiz_alinmaz() -> None:
    assert osm_turleri({"station": "funicular"}) is None
    assert osm_istasyonu({"type": "node", "id": 1, "lat": 1, "lon": 2, "tags": {}}) is None


def test_osm_istasyonu_bina_merkezi() -> None:
    oge = {"type": "way", "id": 9, "center": {"lat": 40.9, "lon": 29.2}, "tags": {"name": "A"}}
    assert osm_istasyonu(oge) == _ist("way/9", "A", 40.9, 29.2)


@pytest.mark.parametrize(
    ("a", "b", "beklenen"),
    [
        ("Deneme", "deneme", "tam"),
        ("Örnek-Çarşı", "Örnek - Çarşı", "tam"),
        ("Örnek-Çarşı", "Çarşı-Örnek", "tam"),
        ("Deneme-Kıyı", "Deneme", "kismi"),
        ("Deneme Merkez", "Deneme", "kismi"),
        ("Denemeler", "Deneme", None),
        ("Sahil", "Kıyı", None),
    ],
)
def test_ad_eslesmesi(a: str, b: str, beklenen: str | None) -> None:
    assert ad_eslesmesi(a, b) == beklenen


def test_mesafe() -> None:
    assert mesafe_m(40.9, 29.2, 40.9, 29.2) == 0
    assert mesafe_m(40.9, 29.2, 40.909, 29.2) == pytest.approx(1000, rel=0.01)


def test_hat_turu_uymayan_istasyon_secilmez() -> None:
    adaylar = [
        _ist("n/1", "Sahil", 40.90, 29.25, "metro"),
        _ist("n/2", "Sahil", 40.95, 29.35, "marmaray"),
    ]
    karar = istasyon_karari("Sahil", ["mr"], adaylar)
    assert isinstance(karar, IstasyonKarari)
    assert karar.osm.kimlik == "n/2" and karar.guven == GUVEN_TAM


def test_kismi_ad_dusuk_guven() -> None:
    karar = istasyon_karari("Deneme-Kıyı", ["m1"], [_ist("n/1", "Deneme", 40.9, 29.2, "metro")])
    assert isinstance(karar, IstasyonKarari) and karar.guven == GUVEN_KISMI


def test_bulunamaz() -> None:
    assert istasyon_karari("Kayıp", ["m1"], [_ist("n/1", "Deneme", 40.9, 29.2)]) == "osm_bulunamadi"


def test_cok_hatli_istasyon_tutarli_noktayi_secer() -> None:
    # Marmaray noktası tek; metro hattında aynı adlı iki nokta var, biri Marmaray'a yakın
    adaylar = [
        _ist("n/1", "Deneme", 40.900, 29.200, "marmaray"),
        _ist("n/2", "Deneme", 40.902, 29.201, "metro"),
        _ist("n/3", "Deneme", 40.915, 29.215, "metro"),  # başka hattın aynı adlı durağı
    ]
    karar = istasyon_karari("Deneme", ["mr", "m8"], adaylar)
    assert isinstance(karar, IstasyonKarari)
    assert karar.osm.kimlik == "n/1"  # ilk hat Marmaray
    assert karar.yayilim_m < 600


def test_ayni_adli_uzak_istasyonlar_komsuyla_ayrilir() -> None:
    adaylar = [
        _ist("n/1", "Deneme", 40.90, 29.20, "metro"),
        _ist("n/2", "Deneme", 41.05, 28.85, "metro"),
        _ist("n/3", "Kıyı", 41.06, 28.86, "metro"),  # n/2'nin komşusu
    ]
    karar = istasyon_karari("Deneme", ["m7"], adaylar, {"m7": ["Kıyı"]})
    assert isinstance(karar, IstasyonKarari) and karar.osm.kimlik == "n/2"
    # Komşu bilgisi yoksa tahmin edilmez
    assert istasyon_karari("Deneme", ["m7"], adaylar) == "belirsiz"


def test_komsu_iki_adaya_da_yakinsa_belirsiz() -> None:
    adaylar = [
        _ist("n/1", "Deneme", 40.900, 29.200, "metro"),
        _ist("n/2", "Deneme", 40.900, 29.220, "metro"),  # ~1,7 km
        _ist("n/3", "Kıyı", 40.900, 29.210, "metro"),  # ikisinin tam ortası
    ]
    assert istasyon_karari("Deneme", ["m1"], adaylar, {"m1": ["Kıyı"]}) == "belirsiz"
