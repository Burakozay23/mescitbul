import pytest
from pydantic import ValidationError

from app.core.config import Ayarlar


def test_gelistirme_varsayilanlariyla_baslar() -> None:
    ayarlar = Ayarlar(_env_file=None)
    assert ayarlar.ortam == "gelistirme"
    assert ayarlar.gps_esik_m == 100


def test_uretimde_ornek_jwt_anahtari_reddedilir() -> None:
    with pytest.raises(ValidationError, match="JWT_GIZLI_ANAHTAR"):
        Ayarlar(_env_file=None, ortam="uretim", cors_izinli_kaynaklar="https://panel.ornek.com")


def test_uretimde_kisa_jwt_anahtari_reddedilir() -> None:
    with pytest.raises(ValidationError, match="JWT_GIZLI_ANAHTAR"):
        Ayarlar(
            _env_file=None,
            ortam="uretim",
            jwt_gizli_anahtar="kisa",
            cors_izinli_kaynaklar="https://panel.ornek.com",
        )


def test_uretimde_localhost_cors_reddedilir() -> None:
    with pytest.raises(ValidationError, match="CORS"):
        Ayarlar(_env_file=None, ortam="uretim", jwt_gizli_anahtar="x" * 48)


def test_uretimde_gecerli_ayarlar_kabul_edilir() -> None:
    ayarlar = Ayarlar(
        _env_file=None,
        ortam="uretim",
        jwt_gizli_anahtar="x" * 48,
        cors_izinli_kaynaklar="https://panel.ornek.com, https://yedek.ornek.com",
    )
    assert ayarlar.cors_kaynak_listesi == ["https://panel.ornek.com", "https://yedek.ornek.com"]


def test_gps_esigi_sinirlarin_disinda_reddedilir() -> None:
    with pytest.raises(ValidationError):
        Ayarlar(_env_file=None, gps_esik_m=0)
