from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.veritabani import BAGLANTI_ZAMAN_ASIMI_SN, oturum_ac
from app.main import uygulama

pytestmark = pytest.mark.entegrasyon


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


def test_canlilik(istemci: TestClient) -> None:
    yanit = istemci.get("/api/v1/saglik")
    assert yanit.status_code == 200
    assert yanit.json() == {"durum": "calisiyor"}


def test_hazirlik_veritabani_ve_postgis(istemci: TestClient) -> None:
    yanit = istemci.get("/api/v1/saglik/hazir")
    assert yanit.status_code == 200
    govde = yanit.json()
    assert govde["durum"] == "hazir"
    assert govde["veritabani"] is True
    assert govde["postgis_surumu"].startswith("3.")


def test_hazirlik_veritabani_yokken_503(motor: Engine) -> None:
    from sqlalchemy import create_engine

    # Uygulamanın motoruyla aynı zaman aşımı; yoksa Windows'ta bu test ~130 sn sürer
    bozuk = create_engine(
        "postgresql+psycopg://yok:yok@127.0.0.1:1/yok",
        connect_args={"connect_timeout": BAGLANTI_ZAMAN_ASIMI_SN},
    )
    fabrika = sessionmaker(bind=bozuk)

    def bozuk_oturum() -> Iterator[Session]:
        with fabrika() as oturum:
            yield oturum

    uygulama.dependency_overrides[oturum_ac] = bozuk_oturum
    try:
        with TestClient(uygulama) as c:
            yanit = c.get("/api/v1/saglik/hazir")
        assert yanit.status_code == 503
        assert yanit.json()["veritabani"] is False
    finally:
        uygulama.dependency_overrides.clear()
