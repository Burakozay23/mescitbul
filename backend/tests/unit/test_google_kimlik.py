"""Google kimlik belgesi doğrulama kuralları (uydurma anahtarla, ağsız)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest

from app.core.config import Ayarlar
from app.integrations.google_kimlik import (
    GoogleAnahtarHatasi,
    GoogleKimlikDogrulayici,
    GoogleKimlikHatasi,
)
from tests.google_ornekleri import YABANCI_ANAHTAR, belge, dogrulayici


def test_gecerli_belge_kimligi_verir() -> None:
    kimlik = dogrulayici().dogrula(belge())
    assert kimlik.google_kimligi == "110000000000000000001"
    assert kimlik.eposta == "deneme@example.com"
    assert kimlik.ad == "Deneme Kullanıcı"


def test_yayinci_https_olmadan_da_kabul() -> None:
    assert dogrulayici().dogrula(belge(iss="accounts.google.com")).eposta


def test_eposta_dogrulandi_metin_olarak_kabul() -> None:
    # Google'ın belgesindeki örnek yanıtta değer metin: "true"
    assert dogrulayici().dogrula(belge(email_verified="true")).eposta


def test_ad_yoksa_bos() -> None:
    assert dogrulayici().dogrula(belge(name=None)).ad is None


def test_birden_fazla_istemci_kimligi() -> None:
    d = dogrulayici(("baska.apps.googleusercontent.com", "ikinci.apps.googleusercontent.com"))
    assert d.dogrula(belge(aud="ikinci.apps.googleusercontent.com")).eposta


simdi = datetime.now(UTC)

GECERSIZLER: dict[str, dict[str, Any]] = {
    "baska_uygulamanin_belgesi": {"aud": "baska.apps.googleusercontent.com"},
    "yanlis_yayinci": {"iss": "https://sahte.example.com"},
    "suresi_dolmus": {"iat": simdi - timedelta(hours=2), "exp": simdi - timedelta(hours=1)},
    "eposta_dogrulanmamis": {"email_verified": False},
    "eposta_dogrulanmamis_metin": {"email_verified": "false"},
    "eposta_yok": {"email": None},
    "sub_yok": {"sub": None},
}


@pytest.mark.parametrize("degisiklik", GECERSIZLER.values(), ids=GECERSIZLER.keys())
def test_gecersiz_belge_reddedilir(degisiklik: dict[str, Any]) -> None:
    with pytest.raises(GoogleKimlikHatasi):
        dogrulayici().dogrula(belge(**degisiklik))


def test_baska_anahtarla_imzalanmis_belge_reddedilir() -> None:
    with pytest.raises(GoogleKimlikHatasi):
        dogrulayici().dogrula(belge(anahtar=YABANCI_ANAHTAR))


def test_imzasiz_belge_reddedilir() -> None:
    sahte = jwt.encode({"sub": "1", "aud": "x"}, key=None, algorithm="none")  # type: ignore[arg-type]
    with pytest.raises(GoogleKimlikHatasi):
        dogrulayici().dogrula(sahte)


def test_bozuk_metin_reddedilir() -> None:
    with pytest.raises(GoogleKimlikHatasi):
        dogrulayici().dogrula("bu-bir-belge-degil")


def test_anahtar_alinamazsa_ayri_hata() -> None:
    def ulasilamaz(_: str) -> Any:
        raise jwt.PyJWKClientConnectionError("ağ yok")

    d = GoogleKimlikDogrulayici(["x"], anahtar_bulucu=ulasilamaz)
    with pytest.raises(GoogleAnahtarHatasi):
        d.dogrula(belge())


def test_taninmayan_anahtar_kimligi_belge_hatasidir() -> None:
    def bilinmiyor(_: str) -> Any:
        raise jwt.PyJWKClientError("kid bulunamadı")

    d = GoogleKimlikDogrulayici(["x"], anahtar_bulucu=bilinmiyor)
    with pytest.raises(GoogleKimlikHatasi):
        d.dogrula(belge())


def test_istemci_kimlikleri_ayari_virgulle_ayrilir() -> None:
    a = Ayarlar(google_istemci_kimlikleri=" bir.apps , iki.apps ,")
    assert a.google_istemci_kimlik_listesi == ["bir.apps", "iki.apps"]
    assert Ayarlar(google_istemci_kimlikleri="").google_istemci_kimlik_listesi == []
