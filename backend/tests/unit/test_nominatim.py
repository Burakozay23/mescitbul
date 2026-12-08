"""Nominatim istemcisi: uydurma yanıtlarla (gerçek yanıtın alan yapısı korunarak)."""

from typing import Any

import httpx
import pytest

from app.integrations.osm.nominatim import GeokodSonucu, NominatimIstemcisi, sonucu_coz
from app.integrations.temel import DisKaynakHatasi


def _oge(**degisen: Any) -> dict[str, Any]:
    oge: dict[str, Any] = {
        "osm_type": "way",
        "osm_id": 123,
        "lat": "40.9001",
        "lon": "29.2202",
        "place_rank": 26,
        "address": {
            "road": "Deneme Sokağı",
            "suburb": "Örnek Mahallesi",
            "town": "Pendik",
            "province": "İstanbul",
        },
    }
    oge.update(degisen)
    return oge


def test_sonucu_coz() -> None:
    sonuc = sonucu_coz(_oge())
    assert sonuc == GeokodSonucu(
        enlem=40.9001,
        boylam=29.2202,
        place_rank=26,
        ilce="Pendik",
        mahalle="Örnek Mahallesi",
        yol="Deneme Sokağı",
        osm="way/123",
    )
    assert sonuc.hassasiyet == "yol"


@pytest.mark.parametrize(("rank", "beklenen"), [(30, "ev"), (26, "yol"), (27, "yol"), (16, None)])
def test_hassasiyet(rank: int, beklenen: str | None) -> None:
    assert sonucu_coz(_oge(place_rank=rank)).hassasiyet == beklenen


def test_mahalle_yedek_anahtar() -> None:
    sonuc = sonucu_coz(_oge(address={"neighbourhood": "Deneme Mahallesi", "town": "Pendik"}))
    assert sonuc.mahalle == "Deneme Mahallesi"
    assert sonuc.yol is None


def test_bozuk_yanit_hata_verir() -> None:
    with pytest.raises(DisKaynakHatasi, match="beklenen biçimde"):
        sonucu_coz({"lon": "29.0"})


def _istemci(isleyici: Any) -> NominatimIstemcisi:
    return NominatimIstemcisi(httpx.Client(transport=httpx.MockTransport(isleyici)), "http://geo/")


def test_yapili_ara_parametreleri_ve_sonuc() -> None:
    gelen: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        gelen.append(istek)
        return httpx.Response(200, json=[_oge()])

    sonuc = _istemci(isleyici).yapili_ara("1 Deneme Sokağı", "Pendik", "İstanbul")

    assert sonuc is not None and sonuc.ilce == "Pendik"
    parametreler = gelen[0].url.params
    assert gelen[0].url.path == "/search"
    assert parametreler["street"] == "1 Deneme Sokağı"
    assert parametreler["county"] == "Pendik"
    assert parametreler["city"] == "İstanbul"
    assert parametreler["format"] == "jsonv2"
    assert parametreler["addressdetails"] == "1"


def test_sonuc_yoksa_none() -> None:
    assert _istemci(lambda _: httpx.Response(200, json=[])).yapili_ara("x", "y", "z") is None


def test_http_hatasi() -> None:
    with pytest.raises(DisKaynakHatasi, match="HTTP 500"):
        _istemci(lambda _: httpx.Response(500, text="hata")).yapili_ara("x", "y", "z")


def test_ulasilamazsa_aciklayici_hata() -> None:
    def isleyici(istek: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("baglanti reddedildi", request=istek)

    with pytest.raises(DisKaynakHatasi, match="--profile geokod"):
        _istemci(isleyici).yapili_ara("x", "y", "z")
