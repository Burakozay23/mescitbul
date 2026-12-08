"""MetroMescit sayfa çözümleyicisi ve istemcisi (uydurma sayfalarla)."""

from typing import Any

import httpx
import pytest

from app.integrations.metromescit.cozumle import (
    alan_oku,
    fiziksel_istasyonlar,
    gomulu_metin,
    hat_sluglari,
)
from app.integrations.metromescit.istemci import MetroMescitIstemcisi
from app.integrations.temel import DisKaynakHatasi
from tests.metromescit_ornekleri import ANA_SAYFA, hat_sayfalari


def test_parcalara_bolunmus_veri_birlestirilir() -> None:
    metin = gomulu_metin(hat_sayfalari()["m1"])
    duraklar = alan_oku(metin, "stations")
    assert [d["name"] for d in duraklar][:2] == ["Örnek Çarşı", "Deneme"]
    assert alan_oku(metin, "physicalById")["f-deneme"]["has_wudu"] is True


def test_gomulu_veri_yoksa_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="site yapısı değişmiş"):
        gomulu_metin("<html></html>")


def test_alan_yoksa_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="'stations' alanı yok"):
        alan_oku('{"baska":1}', "stations")


def test_hat_sluglari_tekrarsiz_ve_sirali() -> None:
    assert hat_sluglari(ANA_SAYFA) == ["mr", "m1"]
    with pytest.raises(DisKaynakHatasi):
        hat_sluglari("<html></html>")


def test_fiziksel_istasyonlar() -> None:
    istasyonlar = {i.ad: i for i in fiziksel_istasyonlar(hat_sayfalari())}

    assert len(istasyonlar) == 6  # "Deneme" iki hatta ama tek fiziksel istasyon
    deneme = istasyonlar["Deneme"]
    assert deneme.hatlar == ["mr", "m1"]
    assert deneme.mescit_var and deneme.abdest is True
    # Metinler hangi hattın kaydında doluysa oradan alınır
    assert deneme.notlar == "Turnikeden çıkın"
    assert deneme.kat == "1 kat yukarıda"
    assert deneme.komsular == {"mr": ["Sahil"], "m1": ["Örnek Çarşı", "Kıyı"]}

    assert not istasyonlar["Örnek Çarşı"].mescit_var  # durum "no"
    assert not istasyonlar["Kıyı"].mescit_var  # var ama açılmamış
    assert istasyonlar["Sahil"].dogrulama_kaynagi == "hearsay"
    assert istasyonlar["Uzak"].abdest is None


def test_istemci_ana_sayfadan_hatlari_okur_ve_bekler() -> None:
    istenen: list[str] = []
    beklemeler: list[float] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        istenen.append(istek.url.path)
        if istek.url.path == "/tr":
            return httpx.Response(200, text=ANA_SAYFA)
        return httpx.Response(200, text=f"sayfa {istek.url.path}")

    istemci = MetroMescitIstemcisi(
        httpx.Client(transport=httpx.MockTransport(isleyici)),
        "http://site/",
        uyu=beklemeler.append,
    )
    sayfalar = istemci.hat_sayfalari()

    assert istenen == ["/tr", "/tr/hat/mr", "/tr/hat/m1"]
    assert sayfalar["m1"] == "sayfa /tr/hat/m1"
    assert beklemeler == [1.0, 1.0]


@pytest.mark.parametrize(
    ("isleyici", "beklenen"),
    [
        (lambda _: httpx.Response(503), "HTTP 503"),
        (lambda i: (_ for _ in ()).throw(httpx.ConnectError("yok", request=i)), "ulaşılamadı"),
    ],
)
def test_istemci_hatalari(isleyici: Any, beklenen: str) -> None:
    istemci = MetroMescitIstemcisi(
        httpx.Client(transport=httpx.MockTransport(isleyici)), "http://site"
    )
    with pytest.raises(DisKaynakHatasi, match=beklenen):
        istemci.hat_sayfalari()
