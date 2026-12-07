"""Diyanet istemcisi testleri. Ağa çıkılmaz; httpx.MockTransport sahte sunucu görevi görür."""

from collections.abc import Callable
from typing import Any

import httpx
import pytest

from app.core.config import Ayarlar
from app.integrations.diyanet.istemci import DiyanetBaglantiAyarlari, DiyanetIstemcisi
from app.integrations.temel import DisKaynakHatasi

BAGLANTI = DiyanetBaglantiAyarlari(
    veri_url="https://ornek.test/veri",
    pano_kimligi="pano-1",
    il_filtre_alani="il-alani",
    ilce_filtre_alani="ilce-alani",
)


def _istemci(
    isleyici: Callable[[httpx.Request], httpx.Response],
    beklemeler: list[float],
    **ayar: Any,
) -> DiyanetIstemcisi:
    http = httpx.Client(transport=httpx.MockTransport(isleyici))
    return DiyanetIstemcisi(BAGLANTI, http, uyu=beklemeler.append, **ayar)


def _sayfa(kayit_sayisi: int, toplam: int, devami: bool) -> dict[str, Any]:
    return {
        "data": [{"k": i} for i in range(kayit_sayisi)],
        "total_count": toplam,
        "has_more": devami,
        "offset": 0,
        "limit": 2,
    }


def test_sayfalama_ve_filtre_bicimi() -> None:
    istekler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        istekler.append(istek)
        offset = int(istek.url.params["offset"])
        return httpx.Response(200, json=_sayfa(2 if offset < 4 else 1, 5, offset < 4))

    beklemeler: list[float] = []
    sayfalar = list(
        _istemci(isleyici, beklemeler, sayfa_boyutu=2, bekleme_sn=1.5).sayfalari_getir(
            "İstanbul", "Pendik"
        )
    )

    assert [s.offset for s in sayfalar] == [0, 2, 4]
    assert sum(len(s.kayitlar) for s in sayfalar) == 5
    # İlçe filtresi `filters` değerinin içinde olmalı (ayrı parametre yok sayılıyor)
    assert istekler[0].url.params["filters"] == "il-alani=İstanbul&ilce-alani=Pendik"
    assert "ilce-alani" not in istekler[0].url.params
    assert istekler[0].url.params["dashboard"] == "pano-1"
    assert istekler[0].headers["User-Agent"].startswith("MescitBul")
    # İlk istekten önce değil, sonraki her istekten önce beklenir
    assert beklemeler == [1.5, 1.5]


def test_ilce_yoksa_yalnizca_il_filtresi() -> None:
    istekler: list[httpx.Request] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        istekler.append(istek)
        return httpx.Response(200, json=_sayfa(1, 1, False))

    list(_istemci(isleyici, []).sayfalari_getir("İstanbul"))
    assert istekler[0].url.params["filters"] == "il-alani=İstanbul"


def test_gecici_hatada_yeniden_dener() -> None:
    yanitlar = iter([httpx.Response(503), httpx.Response(200, json=_sayfa(1, 1, False))])
    beklemeler: list[float] = []
    sayfalar = list(
        _istemci(lambda _: next(yanitlar), beklemeler, bekleme_sn=1.0).sayfalari_getir("İstanbul")
    )
    assert len(sayfalar) == 1
    assert beklemeler == [2.0]  # üstel bekleme: 1.0 * 2**1


def test_kalici_hatada_hemen_durur() -> None:
    with pytest.raises(DisKaynakHatasi, match="HTTP 404"):
        list(_istemci(lambda _: httpx.Response(404, text="yok"), []).sayfalari_getir("İstanbul"))


def test_deneme_hakki_bitince_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="3 denemede"):
        list(_istemci(lambda _: httpx.Response(502), []).sayfalari_getir("İstanbul"))


def test_bos_sayfa_ama_devami_var_sonsuz_donguye_girmez() -> None:
    with pytest.raises(DisKaynakHatasi, match="boş sayfa"):
        list(
            _istemci(lambda _: httpx.Response(200, json=_sayfa(0, 5, True)), []).sayfalari_getir(
                "İstanbul"
            )
        )


def test_toplam_asilirsa_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="aştı"):
        list(
            _istemci(lambda _: httpx.Response(200, json=_sayfa(3, 2, True)), []).sayfalari_getir(
                "İstanbul"
            )
        )


@pytest.mark.parametrize(
    "govde",
    [
        {"data": "metin", "total_count": 1, "has_more": False},
        {"data": [], "total_count": "1", "has_more": False},
        {"data": [], "total_count": 1},
        [],
    ],
)
def test_beklenmeyen_yanit_yapisi_hata(govde: Any) -> None:
    with pytest.raises(DisKaynakHatasi):
        list(_istemci(lambda _: httpx.Response(200, json=govde), []).sayfalari_getir("İstanbul"))


def test_eksik_ayarlar_adlariyla_bildirilir() -> None:
    with pytest.raises(DisKaynakHatasi, match=r"DIYANET_VERI_URL.*DIYANET_PANO_KIMLIGI"):
        DiyanetBaglantiAyarlari.ayarlardan(
            Ayarlar(
                diyanet_veri_url=None,
                diyanet_pano_kimligi=None,
                diyanet_il_filtre_alani="a",
                diyanet_ilce_filtre_alani="b",
            )
        )
