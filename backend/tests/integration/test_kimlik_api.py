"""Giriş, kart yenileme, çıkış ve /ben uç noktaları (gerçek PostgreSQL, uydurma Google belgesi)."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.bagimliliklar import google_dogrulayici
from app.core.config import ayarlari_getir
from app.core.veritabani import oturum_ac
from app.integrations.google_kimlik import GoogleKimlikDogrulayici
from app.main import uygulama
from tests.google_ornekleri import YABANCI_ANAHTAR, belge, dogrulayici

pytestmark = pytest.mark.entegrasyon

GIRIS = "/api/v1/auth/google"
YENILE = "/api/v1/auth/yenile"
CIKIS = "/api/v1/auth/cikis"
BEN = "/api/v1/ben"


@pytest.fixture
def istemci(motor: Engine) -> Iterator[TestClient]:
    fabrika = sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)

    def test_oturumu() -> Iterator[Session]:
        with fabrika() as oturum:
            yield oturum

    uygulama.dependency_overrides[oturum_ac] = test_oturumu
    uygulama.dependency_overrides[google_dogrulayici] = lambda: dogrulayici()
    with TestClient(uygulama) as c:
        yield c
    uygulama.dependency_overrides.clear()
    with motor.begin() as b:
        b.execute(text("DELETE FROM oturumlar"))
        b.execute(text("DELETE FROM kullanicilar"))


def _giris(istemci: TestClient, **degisiklik: Any) -> dict[str, Any]:
    yanit = istemci.post(GIRIS, json={"kimlik_belgesi": belge(**degisiklik)})
    assert yanit.status_code == 200, yanit.text
    sonuc: dict[str, Any] = yanit.json()
    return sonuc


def _ben(istemci: TestClient, erisim_karti: str) -> Any:
    return istemci.get(BEN, headers={"Authorization": f"Bearer {erisim_karti}"})


def _hata(yanit: Any, durum: int, kod: str) -> None:
    assert yanit.status_code == durum, yanit.text
    assert yanit.headers["content-type"].startswith("application/problem+json")
    assert yanit.json()["kod"] == kod
    if durum == 401:
        assert yanit.headers["www-authenticate"] == "Bearer"


# --- Google ile giriş ---


def test_ilk_giris_hesap_olusturur_ve_kart_verir(istemci: TestClient, motor: Engine) -> None:
    kartlar = _giris(istemci)

    assert kartlar["kart_turu"] == "Bearer"
    assert kartlar["erisim_karti_suresi_sn"] == 15 * 60
    assert kartlar["kullanici"]["eposta"] == "deneme@example.com"
    assert kartlar["kullanici"]["rol"] == "kullanici"
    bitis = datetime.fromisoformat(kartlar["yenileme_karti_bitisi"])
    assert bitis - datetime.now(UTC) > timedelta(days=89)

    ben = _ben(istemci, kartlar["erisim_karti"])
    assert ben.status_code == 200
    assert ben.json() == kartlar["kullanici"]

    with motor.connect() as b:
        # Kartın kendisi değil, yalnızca özeti saklanır
        ozet = b.execute(text("SELECT token_ozeti FROM oturumlar")).scalar_one()
        assert ozet != kartlar["yenileme_karti"]
        assert len(ozet) == 64


def test_ikinci_giris_ayni_hesap_eposta_ve_ad_guncellenir(istemci: TestClient) -> None:
    ilk = _giris(istemci)
    ikinci = _giris(istemci, email="yeni@example.com", name="Yeni Ad")

    assert ikinci["kullanici"]["id"] == ilk["kullanici"]["id"]
    assert ikinci["kullanici"]["eposta"] == "yeni@example.com"
    assert ikinci["kullanici"]["gorunen_ad"] == "Yeni Ad"


def test_istemcinin_gonderdigi_rol_dikkate_alinmaz(istemci: TestClient) -> None:
    yanit = istemci.post(GIRIS, json={"kimlik_belgesi": belge(), "rol": "yonetici"})
    assert yanit.json()["kullanici"]["rol"] == "kullanici"


@pytest.mark.parametrize(
    "degisiklik",
    [{"aud": "baska.apps.googleusercontent.com"}, {"email_verified": False}],
    ids=["baska_uygulama", "eposta_dogrulanmamis"],
)
def test_gecersiz_google_belgesi_401(istemci: TestClient, degisiklik: dict[str, Any]) -> None:
    yanit = istemci.post(GIRIS, json={"kimlik_belgesi": belge(**degisiklik)})
    _hata(yanit, 401, "GOOGLE_KIMLIGI_GECERSIZ")


def test_baska_anahtarla_imzali_google_belgesi_401(istemci: TestClient) -> None:
    yanit = istemci.post(GIRIS, json={"kimlik_belgesi": belge(anahtar=YABANCI_ANAHTAR)})
    _hata(yanit, 401, "GOOGLE_KIMLIGI_GECERSIZ")


def test_google_yapilandirilmamissa_503(istemci: TestClient) -> None:
    uygulama.dependency_overrides[google_dogrulayici] = lambda: GoogleKimlikDogrulayici(
        [], anahtar_bulucu=lambda _: None
    )
    _hata(istemci.post(GIRIS, json={"kimlik_belgesi": belge()}), 503, "GOOGLE_GIRISI_KAPALI")


def test_kapali_hesap_giremez_ve_karti_gecmez(istemci: TestClient, motor: Engine) -> None:
    kartlar = _giris(istemci)
    with motor.begin() as b:
        b.execute(text("UPDATE kullanicilar SET aktif_mi = false"))

    _hata(istemci.post(GIRIS, json={"kimlik_belgesi": belge()}), 403, "HESAP_KAPALI")
    _hata(_ben(istemci, kartlar["erisim_karti"]), 403, "HESAP_KAPALI")
    yanit = istemci.post(YENILE, json={"yenileme_karti": kartlar["yenileme_karti"]})
    _hata(yanit, 403, "HESAP_KAPALI")


# --- erişim kartı ---


def test_kartsiz_istek_401(istemci: TestClient) -> None:
    _hata(istemci.get(BEN), 401, "GIRIS_GEREKLI")


def test_bozuk_kart_401(istemci: TestClient) -> None:
    _hata(_ben(istemci, "bozuk.kart.metni"), 401, "ERISIM_KARTI_GECERSIZ")


def _elle_kart(kullanici_id: str, anahtar: str | None = None, **degisiklik: Any) -> str:
    simdi = datetime.now(UTC)
    icerik: dict[str, Any] = {
        "sub": kullanici_id,
        "iss": "mescitbul",
        "aud": "mescitbul-api",
        "iat": simdi,
        "exp": simdi + timedelta(minutes=15),
    }
    icerik.update(degisiklik)
    return jwt.encode(icerik, anahtar or ayarlari_getir().jwt_gizli_anahtar, algorithm="HS256")


def test_suresi_dolmus_erisim_karti_401(istemci: TestClient) -> None:
    kimlik = _giris(istemci)["kullanici"]["id"]
    gecmis = datetime.now(UTC) - timedelta(minutes=1)
    kart = _elle_kart(kimlik, iat=gecmis - timedelta(minutes=15), exp=gecmis)
    _hata(_ben(istemci, kart), 401, "ERISIM_KARTI_SURESI_DOLDU")


def test_baska_anahtarla_imzali_erisim_karti_401(istemci: TestClient) -> None:
    kimlik = _giris(istemci)["kullanici"]["id"]
    sahte = _elle_kart(kimlik, anahtar="baskasinin_anahtari_en_az_otuz_iki_karakter_uzun")
    _hata(_ben(istemci, sahte), 401, "ERISIM_KARTI_GECERSIZ")


def test_var_olmayan_kullanici_icin_kart_401(istemci: TestClient) -> None:
    _hata(_ben(istemci, _elle_kart(str(uuid.uuid4()))), 401, "ERISIM_KARTI_GECERSIZ")


def test_rol_karttan_degil_veritabanindan_okunur(istemci: TestClient, motor: Engine) -> None:
    kartlar = _giris(istemci)
    with motor.begin() as b:
        b.execute(text("UPDATE kullanicilar SET rol = 'yonetici'"))
    assert _ben(istemci, kartlar["erisim_karti"]).json()["rol"] == "yonetici"


# --- yenileme ---


def _yenile(istemci: TestClient, kart: str) -> Any:
    return istemci.post(YENILE, json={"yenileme_karti": kart})


def test_yenileme_yeni_kartlar_verir_eskisi_gecersiz(istemci: TestClient) -> None:
    ilk = _giris(istemci)
    yanit = _yenile(istemci, ilk["yenileme_karti"])
    assert yanit.status_code == 200, yanit.text
    yeni = yanit.json()

    assert yeni["yenileme_karti"] != ilk["yenileme_karti"]
    assert yeni["kullanici"]["id"] == ilk["kullanici"]["id"]
    assert _ben(istemci, yeni["erisim_karti"]).status_code == 200
    # Eski kart hemen tekrar gelirse (eşzamanlı istek) yalnızca reddedilir...
    _hata(_yenile(istemci, ilk["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")
    # ...yeni kart çalışmaya devam eder (oturum kapanmaz)
    assert _yenile(istemci, yeni["yenileme_karti"]).status_code == 200


def test_yenileme_suresi_her_kullanimda_bastan_baslar(istemci: TestClient, motor: Engine) -> None:
    ilk = _giris(istemci)
    # 80 gün önce verilmiş gibi: 10 günü kalmış
    with motor.begin() as b:
        b.execute(text("UPDATE oturumlar SET gecerlilik_bitisi = now() + interval '10 days'"))

    yeni = _yenile(istemci, ilk["yenileme_karti"]).json()

    bitis = datetime.fromisoformat(yeni["yenileme_karti_bitisi"])
    assert bitis - datetime.now(UTC) > timedelta(days=89)


def test_eski_kart_sonradan_gelirse_tum_oturum_kapanir(istemci: TestClient, motor: Engine) -> None:
    ilk = _giris(istemci)
    yeni = _yenile(istemci, ilk["yenileme_karti"]).json()
    # Eski kart 2 dakika önce değiştirilmiş gibi (eşzamanlı istek payı geçti)
    with motor.begin() as b:
        b.execute(
            text(
                "UPDATE oturumlar SET iptal_zamani = now() - interval '2 minutes', "
                "son_kullanim_zamani = now() - interval '2 minutes' "
                "WHERE son_kullanim_zamani IS NOT NULL"
            )
        )

    # Çalınmış kart gibi: eski kart yeniden kullanıldı
    _hata(_yenile(istemci, ilk["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")
    # Aynı girişten türeyen yeni kart da artık geçmez
    _hata(_yenile(istemci, yeni["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")


def test_baska_cihazin_oturumu_etkilenmez(istemci: TestClient, motor: Engine) -> None:
    telefon = _giris(istemci)
    tablet = _giris(istemci)
    _yenile(istemci, telefon["yenileme_karti"])
    with motor.begin() as b:
        b.execute(
            text(
                "UPDATE oturumlar SET iptal_zamani = now() - interval '2 minutes' "
                "WHERE son_kullanim_zamani IS NOT NULL"
            )
        )
    _hata(_yenile(istemci, telefon["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")

    assert _yenile(istemci, tablet["yenileme_karti"]).status_code == 200


def test_suresi_dolmus_yenileme_karti_401(istemci: TestClient, motor: Engine) -> None:
    ilk = _giris(istemci)
    with motor.begin() as b:
        b.execute(text("UPDATE oturumlar SET gecerlilik_bitisi = now() - interval '1 second'"))
    _hata(_yenile(istemci, ilk["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")


def test_bilinmeyen_yenileme_karti_401(istemci: TestClient) -> None:
    _hata(_yenile(istemci, "uydurma-kart"), 401, "YENILEME_KARTI_GECERSIZ")


# --- çıkış ---


def test_cikistan_sonra_yenileme_karti_gecmez(istemci: TestClient) -> None:
    kartlar = _giris(istemci)
    yanit = istemci.post(CIKIS, json={"yenileme_karti": kartlar["yenileme_karti"]})
    assert yanit.status_code == 204

    _hata(_yenile(istemci, kartlar["yenileme_karti"]), 401, "YENILEME_KARTI_GECERSIZ")


def test_bilinmeyen_kartla_cikis_yine_204(istemci: TestClient) -> None:
    assert istemci.post(CIKIS, json={"yenileme_karti": "uydurma"}).status_code == 204
