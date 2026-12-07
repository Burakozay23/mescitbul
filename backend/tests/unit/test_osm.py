"""OSM yardımcıları ve Overpass istemcisi (ağa çıkılmaz)."""

from typing import Any

import httpx
import pytest

from app.integrations.osm.overpass import (
    OverpassIstemcisi,
    ibadet_yeri_sorgusu,
    sinir_sorgusu,
)
from app.integrations.temel import DisKaynakHatasi
from app.services.osm_yukleme import cemevi_mi, nokta_koordinati, wkt_cizgileri


def test_sorgular_il_adini_icerir_ve_sabit_sehir_yok() -> None:
    assert '["name"="Ankara"]' in sinir_sorgusu("Ankara")
    assert "admin_level" in sinir_sorgusu("Ankara")
    assert '"religion"="muslim"' in ibadet_yeri_sorgusu("Ankara")
    assert "İstanbul" not in ibadet_yeri_sorgusu("Ankara")


def test_il_adinda_tirnak_reddedilir() -> None:
    with pytest.raises(ValueError):
        sinir_sorgusu('Ankara"];out;')


def test_wkt_cizgileri_yalnizca_yol_uyelerini_kullanir() -> None:
    iliski = {
        "members": [
            {"type": "way", "geometry": [{"lat": 1, "lon": 2}, {"lat": 3, "lon": 4}]},
            {"type": "node", "lat": 9, "lon": 9},
            {"type": "relation"},
        ]
    }
    assert wkt_cizgileri(iliski) == "MULTILINESTRING((2 1, 4 3))"
    assert wkt_cizgileri({"members": []}) is None


def test_nokta_koordinati() -> None:
    assert nokta_koordinati({"lat": 41.0, "lon": 29.0}) == (41.0, 29.0)
    assert nokta_koordinati({"center": {"lat": 41.0, "lon": 29.0}}) == (41.0, 29.0)
    assert nokta_koordinati({"type": "way"}) is None


def test_cemevi_tanima() -> None:
    assert cemevi_mi({"name": "Örnek Cemevi"})
    assert cemevi_mi({"name": "Örnek", "denomination": "alevi"})
    assert not cemevi_mi({"name": "Örnek Camii"})


def _istemci(yanitlar: list[httpx.Response], beklemeler: list[float]) -> OverpassIstemcisi:
    sira = iter(yanitlar)
    http = httpx.Client(transport=httpx.MockTransport(lambda _: next(sira)))
    return OverpassIstemcisi(http, bekleme_sn=10, uyu=beklemeler.append)


def test_overpass_mesgulken_bekleyip_yeniden_dener() -> None:
    govde: dict[str, Any] = {"elements": [{"type": "node", "id": 1}]}
    beklemeler: list[float] = []
    sonuc = _istemci([httpx.Response(502), httpx.Response(200, json=govde)], beklemeler).sorgula(
        "sorgu"
    )
    assert sonuc == govde
    assert beklemeler == [10]


def test_overpass_kalici_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="HTTP 400"):
        _istemci([httpx.Response(400, text="sözdizimi")], []).sorgula("sorgu")


def test_overpass_zaman_asimi_uyarisi_hata_sayilir() -> None:
    govde = {"elements": [], "remark": "runtime error: Query timed out"}
    with pytest.raises(DisKaynakHatasi, match="tamamlanamadı"):
        _istemci([httpx.Response(200, json=govde)], []).sorgula("sorgu")
