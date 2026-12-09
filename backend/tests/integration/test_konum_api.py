"""Konum, bölge ve sözlük uç noktalarının gerçek PostGIS'e karşı testleri (uydurma kayıtlar)."""

import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.veritabani import oturum_ac
from app.main import uygulama

pytestmark = pytest.mark.entegrasyon

MERKEZ = (40.90, 29.20)  # (enlem, boylam)


@pytest.fixture
def istemci(motor: Engine) -> Iterator[TestClient]:
    fabrika = sessionmaker(bind=motor)

    def test_oturumu() -> Iterator[Session]:
        with fabrika() as oturum:
            yield oturum

    uygulama.dependency_overrides[oturum_ac] = test_oturumu
    with TestClient(uygulama) as c:
        yield c
    uygulama.dependency_overrides.clear()
    with motor.begin() as b:
        b.execute(text("TRUNCATE konum_ozellik_degerleri, konumlar CASCADE"))
        b.execute(text("UPDATE ilceler SET sinir = NULL"))


def _konum(motor: Engine, ad: str, **ayar: Any) -> str:
    """Varsayılan: Pendik'te, herkese açık bir cami. Konum ya (enlem, boylam) ya da merkeze
    göre (mesafe_m, yon_derece) ile verilir."""
    d: dict[str, Any] = {
        "ad": ad,
        "ilce": "Pendik",
        "tur": "cami",
        "tesis": "bagimsiz_cami",
        "durum": "aktif",
        "dogrulama": "dogrulandi",
        "koordinat": "dogrulandi",
        "enlem": MERKEZ[0],
        "boylam": MERKEZ[1],
        "mesafe_m": 0.0,
        "yon_derece": 0.0,
        "adres": None,
    }
    d.update(ayar)
    with motor.begin() as b:
        return str(
            b.execute(
                text(
                    """
                    INSERT INTO konumlar (ad, adres, ibadet_yeri_turu, tesis_turu_id, il_id,
                        ilce_id, kaynak, durum, dogrulama_durumu, koordinat_durumu, geom)
                    VALUES (:ad, :adres, :tur,
                        (SELECT id FROM tesis_turleri WHERE anahtar = :tesis), 34,
                        (SELECT id FROM ilceler WHERE il_id = 34 AND ad = :ilce),
                        'cami_listesi', :durum, :dogrulama, :koordinat,
                        ST_Project(ST_MakePoint(:boylam, :enlem)::geography,
                                   :mesafe_m, radians(:yon_derece))::geography)
                    RETURNING id
                    """
                ),
                d,
            ).scalar_one()
        )


def _ozellik(motor: Engine, konum_id: str, anahtar: str, deger: bool) -> None:
    with motor.begin() as b:
        b.execute(
            text(
                "INSERT INTO konum_ozellik_degerleri (konum_id, ozellik_tanimi_id, deger, kaynak) "
                "VALUES (:k, (SELECT id FROM ozellik_tanimlari WHERE anahtar = :a), "
                "CAST(:d AS jsonb), 'cami_listesi')"
            ),
            {"k": konum_id, "a": anahtar, "d": "true" if deger else "false"},
        )


def _adlar(yanit: Any) -> list[str]:
    assert yanit.status_code == 200, yanit.text
    return [k["ad"] for k in yanit.json()["konumlar"]]


def _yakin(istemci: TestClient, **parametre: Any) -> Any:
    return istemci.get(
        "/api/v1/konumlar/yakin",
        params={"enlem": MERKEZ[0], "boylam": MERKEZ[1], **parametre},
    )


# --- yakın ---


def test_yakin_100_metre_icindeki_doner_101_metredeki_donmez(
    istemci: TestClient, motor: Engine
) -> None:
    _konum(motor, "İçerideki Camii", mesafe_m=99.0, yon_derece=0)
    _konum(motor, "Dışarıdaki Camii", mesafe_m=101.0, yon_derece=90)

    yanit = _yakin(istemci, yaricap_m=100)

    assert _adlar(yanit) == ["İçerideki Camii"]
    assert yanit.json()["konumlar"][0]["mesafe_m"] == pytest.approx(99.0, abs=0.5)


def test_yakin_siralama_ve_kirpma(istemci: TestClient, motor: Engine) -> None:
    for mesafe, ad in ((30, "Üçüncü"), (10, "Birinci"), (20, "İkinci")):
        _konum(motor, ad, mesafe_m=mesafe)

    yanit = _yakin(istemci, yaricap_m=1000, adet=2)

    assert _adlar(yanit) == ["Birinci", "İkinci"]
    assert yanit.json()["kirpildi"] is True
    assert _yakin(istemci, yaricap_m=1000, adet=3).json()["kirpildi"] is False


def test_yakin_gecersiz_koordinat_problem_json(istemci: TestClient) -> None:
    yanit = istemci.get("/api/v1/konumlar/yakin", params={"enlem": 91, "boylam": 29})
    assert yanit.status_code == 422
    assert yanit.headers["content-type"].startswith("application/problem+json")
    assert yanit.json()["kod"] == "GECERSIZ_ISTEK"


# --- görünürlük: her herkese açık uç noktada ayrı ayrı ---

GIZLI_DURUMLAR = {
    "Kaldırılmış Gizli": {"durum": "kaldirildi"},
    "Kapanmış Gizli": {"durum": "kalici_kapali"},
    "Doğrulanmamış Gizli": {"dogrulama": "dogrulanmadi"},
    "Koordinatı Doğrulanmamış Gizli": {"koordinat": "dogrulanmadi"},
}


@pytest.fixture
def gizliler(istemci: TestClient, motor: Engine) -> dict[str, str]:
    kimlikler = {"Görünen Gizli Değil": _konum(motor, "Görünen Gizli Değil", mesafe_m=5)}
    for ad, ayar in GIZLI_DURUMLAR.items():
        kimlikler[ad] = _konum(motor, ad, mesafe_m=5, **ayar)
        _ozellik(motor, kimlikler[ad], "kadinlar_bolumu", True)
    return kimlikler


def test_gorunurluk_yakin(istemci: TestClient, gizliler: dict[str, str]) -> None:
    assert _adlar(_yakin(istemci, yaricap_m=1000)) == ["Görünen Gizli Değil"]


def test_gorunurluk_alan(istemci: TestClient, gizliler: dict[str, str]) -> None:
    yanit = istemci.get(
        "/api/v1/konumlar/alan",
        params={"bati": 29.19, "guney": 40.89, "dogu": 29.21, "kuzey": 40.91},
    )
    assert _adlar(yanit) == ["Görünen Gizli Değil"]


def test_gorunurluk_ara(istemci: TestClient, gizliler: dict[str, str]) -> None:
    assert _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": "gizli"})) == [
        "Görünen Gizli Değil"
    ]


def test_gorunurluk_detay(istemci: TestClient, gizliler: dict[str, str]) -> None:
    assert istemci.get(f"/api/v1/konumlar/{gizliler['Görünen Gizli Değil']}").status_code == 200
    for ad in GIZLI_DURUMLAR:
        yanit = istemci.get(f"/api/v1/konumlar/{gizliler[ad]}")
        assert yanit.status_code == 404, ad
        assert yanit.json()["kod"] == "KONUM_BULUNAMADI"


def test_gorunurluk_suzgecle(istemci: TestClient, gizliler: dict[str, str]) -> None:
    # Gizlilerin hepsinde "kadınlar bölümü" var; süzgeç onları geri getirmemeli
    assert _adlar(_yakin(istemci, yaricap_m=1000, ozellik="kadinlar_bolumu")) == []


# --- alan ---


def test_alan_kenardaki_dahil_disaridaki_haric(istemci: TestClient, motor: Engine) -> None:
    _konum(motor, "Kenarda", enlem=40.90, boylam=29.20)
    _konum(motor, "İçeride", enlem=40.905, boylam=29.205)
    _konum(motor, "Dışarıda", enlem=40.90, boylam=29.1999)

    yanit = istemci.get(
        "/api/v1/konumlar/alan",
        params={"bati": 29.20, "guney": 40.90, "dogu": 29.21, "kuzey": 40.91},
    )

    assert sorted(_adlar(yanit)) == ["Kenarda", "İçeride"]
    assert yanit.json()["kirpildi"] is False


def test_alan_cok_buyukse_422(istemci: TestClient) -> None:
    yanit = istemci.get(
        "/api/v1/konumlar/alan", params={"bati": 28.0, "guney": 40.5, "dogu": 30.0, "kuzey": 41.5}
    )
    assert yanit.status_code == 422
    assert yanit.headers["content-type"].startswith("application/problem+json")
    assert yanit.json()["kod"] == "ALAN_COK_BUYUK"
    assert "yakınlaştırın" in yanit.json()["detail"]


def test_alan_ters_sinirlar_422(istemci: TestClient) -> None:
    yanit = istemci.get(
        "/api/v1/konumlar/alan", params={"bati": 29.3, "guney": 40.9, "dogu": 29.2, "kuzey": 41.0}
    )
    assert yanit.status_code == 422
    assert yanit.json()["kod"] == "GECERSIZ_ALAN"


def test_alan_500_siniri_ve_kirpildi(istemci: TestClient, motor: Engine) -> None:
    with motor.begin() as b:
        b.execute(
            text(
                """
                INSERT INTO konumlar (ad, ibadet_yeri_turu, tesis_turu_id, il_id, ilce_id, kaynak,
                    durum, dogrulama_durumu, koordinat_durumu, geom)
                SELECT 'Toplu ' || n, 'cami', (SELECT id FROM tesis_turleri
                        WHERE anahtar = 'bagimsiz_cami'), 34,
                       (SELECT id FROM ilceler WHERE il_id = 34 AND ad = 'Pendik'),
                       'cami_listesi', 'aktif', 'dogrulandi', 'dogrulandi',
                       ST_MakePoint(29.20 + n * 0.00001, 40.90)::geography
                FROM generate_series(1, 501) n
                """
            )
        )
    yanit = istemci.get(
        "/api/v1/konumlar/alan",
        params={"bati": 29.19, "guney": 40.89, "dogu": 29.22, "kuzey": 40.91},
    )
    assert len(_adlar(yanit)) == 500
    assert yanit.json()["kirpildi"] is True


# --- arama ---


@pytest.mark.parametrize("q", ["kadikoy", "KADIKÖY", "Kadıköy", "kadıkoy"])
def test_arama_turkce_karakterden_bagimsiz(istemci: TestClient, motor: Engine, q: str) -> None:
    _konum(motor, "Osmanağa Camii", ilce="Kadıköy")
    _konum(motor, "Başka Camii", ilce="Pendik")
    assert _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": q})) == ["Osmanağa Camii"]


def test_arama_yazim_hatasina_toleransli_ve_tam_eslesme_once(
    istemci: TestClient, motor: Engine
) -> None:
    _konum(motor, "Mihrimah Sultan Camii")
    _konum(motor, "Mihrimah Camii")
    _konum(motor, "Alakasız Mescidi")

    # Yazım hatası: "mihrimha"
    assert "Mihrimah Sultan Camii" in _adlar(
        istemci.get("/api/v1/konumlar/ara", params={"q": "mihrimha sultan"})
    )
    # İki kelimeyi de içeren önce gelir
    assert _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": "mihrimah sultan"}))[0] == (
        "Mihrimah Sultan Camii"
    )


def test_arama_adinda_gecen_adresinde_gecenden_once(istemci: TestClient, motor: Engine) -> None:
    _konum(motor, "Aaa Mescidi", adres="Deneme Mahallesi Yenikapı Sokak No: 2")
    _konum(motor, "Yenikapı Camii")
    _konum(motor, "Yenikapı Merkez Camii")
    adlar = _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": "yenikapi camii"}))
    assert adlar[:2] == ["Yenikapı Camii", "Yenikapı Merkez Camii"]
    assert _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": "yenikapi"}))[-1] == (
        "Aaa Mescidi"
    )


def test_arama_ozel_karakterler_desen_degil(istemci: TestClient, motor: Engine) -> None:
    _konum(motor, "Deneme Camii")
    assert _adlar(istemci.get("/api/v1/konumlar/ara", params={"q": "%_%"})) == []


def test_arama_cok_kisa_422(istemci: TestClient) -> None:
    yanit = istemci.get("/api/v1/konumlar/ara", params={"q": " a "})
    assert yanit.status_code == 422
    assert yanit.json()["kod"] == "ARAMA_COK_KISA"


# --- süzgeçler ---


def test_suzgecler(istemci: TestClient, motor: Engine) -> None:
    kadinli = _konum(motor, "Kadınlar Bölümlü Camii", mesafe_m=10)
    _ozellik(motor, kadinli, "kadinlar_bolumu", True)
    bolumsuz = _konum(motor, "Bölümsüz Camii", mesafe_m=20)
    _ozellik(motor, bolumsuz, "kadinlar_bolumu", False)
    _konum(motor, "İstasyon Mescidi", mesafe_m=30, tur="mescit", tesis="metro_istasyonu")

    assert _adlar(_yakin(istemci, ozellik="kadinlar_bolumu")) == ["Kadınlar Bölümlü Camii"]
    assert _adlar(_yakin(istemci, tur="mescit")) == ["İstasyon Mescidi"]
    assert _adlar(_yakin(istemci, tesis_turu="metro_istasyonu")) == ["İstasyon Mescidi"]

    ozet = _yakin(istemci).json()["konumlar"][0]
    assert ozet["ozellikler"] == ["kadinlar_bolumu"]
    assert ozet["dogrulandi_mi"] is True

    yanit = _yakin(istemci, ozellik="yok_boyle_ozellik")
    assert (yanit.status_code, yanit.json()["kod"]) == (422, "BILINMEYEN_OZELLIK")
    # Filtrelenemeyen özellik de reddedilir
    assert _yakin(istemci, ozellik="kuran_kursu").json()["kod"] == "BILINMEYEN_OZELLIK"
    yanit = _yakin(istemci, tesis_turu="uzay_istasyonu")
    assert (yanit.status_code, yanit.json()["kod"]) == (422, "BILINMEYEN_TESIS_TURU")


# --- detay ---


def test_detay(istemci: TestClient, motor: Engine) -> None:
    kimlik = _konum(motor, "Detay Camii", adres="Örnek Mahallesi Deneme Sokak No: 1")
    _ozellik(motor, kimlik, "kadinlar_bolumu", True)
    _ozellik(motor, kimlik, "tarihi_cami", False)

    govde = istemci.get(f"/api/v1/konumlar/{kimlik}").json()

    assert (govde["ad"], govde["il"], govde["ilce"]) == ("Detay Camii", "İstanbul", "Pendik")
    assert govde["adres"] == "Örnek Mahallesi Deneme Sokak No: 1"
    assert {d["anahtar"]: d["deger"] for d in govde["ozellik_degerleri"]} == {
        "kadinlar_bolumu": True,
        "tarihi_cami": False,
    }
    assert govde["enlem"] == pytest.approx(MERKEZ[0])


def test_detay_bilinmeyen_ve_gecersiz_kimlik(istemci: TestClient) -> None:
    yanit = istemci.get(f"/api/v1/konumlar/{uuid.uuid4()}")
    assert (yanit.status_code, yanit.json()["kod"]) == (404, "KONUM_BULUNAMADI")
    yanit = istemci.get("/api/v1/konumlar/kimlik-degil")
    assert (yanit.status_code, yanit.json()["kod"]) == (422, "GECERSIZ_ISTEK")


# --- bölgeler ve sözlükler ---


def test_bolge_ara(istemci: TestClient, motor: Engine) -> None:
    with motor.begin() as b:
        b.execute(
            text(
                "UPDATE ilceler SET sinir = "
                "ST_Multi(ST_MakeEnvelope(29.2, 40.85, 29.3, 40.95, 4326)) WHERE ad = 'Pendik'"
            )
        )

    pendik = istemci.get("/api/v1/bolgeler/ara", params={"q": "pend"}).json()
    assert [(b["tur"], b["ad"], b["il"]) for b in pendik] == [("ilce", "Pendik", "İstanbul")]
    assert pendik[0]["sinir_kutusu"] == {"bati": 29.2, "guney": 40.85, "dogu": 29.3, "kuzey": 40.95}

    istanbul = istemci.get("/api/v1/bolgeler/ara", params={"q": "ISTANBUL"}).json()
    assert (istanbul[0]["tur"], istanbul[0]["ad"]) == ("il", "İstanbul")
    # İlin kutusu ilçe sınırlarından hesaplanır
    assert istanbul[0]["sinir_kutusu"]["bati"] == pytest.approx(29.2)

    # Alternatif ad: "Eyüp" → Eyüpsultan; sınırı olmayan ilçenin kutusu boş
    eyup = istemci.get("/api/v1/bolgeler/ara", params={"q": "eyup"}).json()
    assert eyup[0]["ad"] == "Eyüpsultan"
    assert eyup[0]["sinir_kutusu"] is None


def test_sozlukler(istemci: TestClient) -> None:
    turler = istemci.get("/api/v1/tesis-turleri").json()
    assert {"anahtar": "metro_istasyonu", "etiket": "Metro istasyonu"} in turler

    ozellikler = {o["anahtar"]: o for o in istemci.get("/api/v1/ozellik-tanimlari").json()}
    assert len(ozellikler) == 10
    assert ozellikler["kadinlar_bolumu"]["filtrelenebilir_mi"] is True
    assert ozellikler["kuran_kursu"]["filtrelenebilir_mi"] is False
    assert "aciklama" not in ozellikler["kadinlar_bolumu"]
