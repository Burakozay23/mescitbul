import pytest

from app.services.eslestirme_kurallari import (
    DiyanetAdayi,
    OsmAdayi,
    ad_benzerligi,
    benzerlik,
    cekirdek_adlar,
    eslestir,
    guven_puani,
    mahalle_anahtari,
    mahalle_uyumlu,
)


@pytest.mark.parametrize(
    ("ad", "beklenen"),
    [
        ("Örnek Mahallesi Deneme Camii", ["ornek deneme", "deneme"]),
        ("Deneme Camii", ["deneme"]),
        ("Deneme Cami", ["deneme"]),
        ("Deneme Câmii", ["deneme"]),
        ("Hz. Deneme Mescidi", ["hazreti deneme"]),
        ("Örnek Mahallesi Camii", ["ornek"]),
        ("Camii", []),
    ],
)
def test_cekirdek_adlar(ad: str, beklenen: list[str]) -> None:
    assert cekirdek_adlar(ad) == beklenen


@pytest.mark.parametrize(
    ("ad", "beklenen"),
    [
        ("Zeyrek (merkez) Mahallesi", "zeyrek"),
        ("Zeyrek Mahallesi", "zeyrek"),
        ("Yeni Mahalle", "yeni"),
        ("Yeni Mahallesi", "yeni"),
        ("Topselvi Mahalesi", "topselvi"),
        (None, None),
        ("", None),
    ],
)
def test_mahalle_anahtari(ad: str | None, beklenen: str | None) -> None:
    assert mahalle_anahtari(ad) == beklenen


def test_mahalle_uyumu_alt_kume_kabul_eder() -> None:
    assert mahalle_uyumlu("Çiftlik Mahallesi", "Çavuşbaşı Çiftlik Mahallesi")
    assert mahalle_uyumlu("Sarıyer Merkez Mahallesi", "Merkez Mahallesi")
    assert not mahalle_uyumlu("Balat Mahallesi", "Fener Mahallesi")
    assert not mahalle_uyumlu(None, "Fener Mahallesi")


def test_benzerlik_ve_bitisik_yazim() -> None:
    assert benzerlik("deneme", "deneme") == 1.0
    assert benzerlik("deneme", "xyz") == 0.0
    assert ad_benzerligi("Şamlı Bahçe Camii", "Şamlıbahçe Cami") == pytest.approx(1.0)
    assert ad_benzerligi("Örnek Mahallesi Deneme Camii", "Deneme Camii") == pytest.approx(1.0)


@pytest.mark.parametrize(
    ("b", "ayni", "tekil", "beklenen"),
    [
        (1.0, True, False, 95),
        (0.85, True, False, 85),
        (1.0, False, True, 75),
        (0.65, True, False, 65),
        (0.85, False, True, 55),
        (1.0, False, False, None),  # mahalle farklı ve ilçede tek değil
        (0.5, True, True, None),  # aday eşiğinin altında
    ],
)
def test_guven_puani(b: float, ayni: bool, tekil: bool, beklenen: int | None) -> None:
    assert guven_puani(b, ayni, tekil) == beklenen


def _d(
    kimlik: str, ad: str, mahalle: str | None = "Örnek Mahallesi", ilce: str = "i1"
) -> DiyanetAdayi:
    return DiyanetAdayi(kimlik, ad, ilce, mahalle)


def _o(kimlik: str, ad: str, mahalle: str | None = "Örnek Mahallesi", ilce: str = "i1") -> OsmAdayi:
    return OsmAdayi(kimlik, ad, ilce, mahalle, 41.0, 29.0)


def test_ayni_mahalle_ve_ayni_ad_en_yuksek_guven() -> None:
    sonuc = eslestir([_d("d1", "Deneme Camii")], [_o("o1", "Deneme Cami"), _o("o2", "Başka Camii")])
    assert [(e.diyanet.kimlik, e.osm.kimlik, e.guven) for e in sonuc.eslesmeler] == [
        ("d1", "o1", 95)
    ]


def test_farkli_ilcedeki_ayni_ad_eslesmez() -> None:
    sonuc = eslestir([_d("d1", "Deneme Camii", ilce="i1")], [_o("o1", "Deneme Camii", ilce="i2")])
    assert sonuc.eslesmeler == []


def test_esit_iki_aday_varsa_eslestirme_yapilmaz() -> None:
    sonuc = eslestir(
        [_d("d1", "Merkez Camii")], [_o("o1", "Merkez Camii"), _o("o2", "Merkez Camii")]
    )
    assert sonuc.eslesmeler == []
    assert sonuc.belirsiz == ["d1"]


def test_bir_osm_noktasina_esit_iki_talip_varsa_kimseye_verilmez() -> None:
    sonuc = eslestir(
        [_d("d1", "Merkez Camii"), _d("d2", "Merkez Camii")], [_o("o1", "Merkez Camii")]
    )
    assert sonuc.eslesmeler == []
    assert sonuc.belirsiz == ["d1", "d2"]


def test_her_osm_noktasi_en_fazla_bir_konuma_verilir() -> None:
    sonuc = eslestir(
        [_d("d1", "Deneme Camii"), _d("d2", "Deneme Yeni Camii", mahalle="Başka Mahallesi")],
        [_o("o1", "Deneme Camii")],
    )
    assert [(e.diyanet.kimlik, e.osm.kimlik) for e in sonuc.eslesmeler] == [("d1", "o1")]


def test_benzemeyen_adlar_eslesmez() -> None:
    sonuc = eslestir([_d("d1", "Deneme Camii")], [_o("o1", "Tamamen Farklı Camii")])
    assert sonuc.eslesmeler == []
    assert sonuc.belirsiz == []
