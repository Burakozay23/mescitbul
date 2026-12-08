"""İstasyon listesi sayfa çözümleyicisi ve istemcisi (uydurma sayfalarla)."""

from typing import Any

import httpx
import pytest

from app.integrations.istasyon_listesi.cozumle import (
    alan_oku,
    fiziksel_istasyonlar,
    gomulu_metin,
    hat_kodlari,
)
from app.integrations.istasyon_listesi.istemci import IstasyonListesiIstemcisi
from app.integrations.temel import DisKaynakHatasi
from tests.istasyon_ornekleri import ANA_SAYFA, esleme, hat_sayfalari


def test_parcalara_bolunmus_veri_birlestirilir() -> None:
    metin = gomulu_metin(hat_sayfalari()["m1"], esleme())
    duraklar = alan_oku(metin, "duraklar")
    assert [d["ad"] for d in duraklar][:2] == ["Örnek Çarşı", "Deneme"]
    assert alan_oku(metin, "binalar")["f-deneme"]["abdest"] is True


def test_gomulu_veri_yoksa_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="sayfa yapısı değişmiş"):
        gomulu_metin("<html></html>", esleme())


def test_alan_yoksa_hata() -> None:
    with pytest.raises(DisKaynakHatasi, match="'duraklar' alanı yok"):
        alan_oku('{"baska":1}', "duraklar")


def test_hat_kodlari_tekrarsiz_ve_sirali() -> None:
    assert hat_kodlari(ANA_SAYFA, esleme()) == ["mr", "m1"]
    with pytest.raises(DisKaynakHatasi):
        hat_kodlari("<html></html>", esleme())


def test_fiziksel_istasyonlar() -> None:
    istasyonlar = {i.ad: i for i in fiziksel_istasyonlar(hat_sayfalari(), esleme())}

    assert len(istasyonlar) == 6  # "Deneme" iki hatta ama tek fiziksel istasyon
    deneme = istasyonlar["Deneme"]
    assert deneme.hatlar == ["mr", "m1"]
    assert deneme.mescit_var and deneme.abdest is True
    # Metinler hangi hattın kaydında doluysa oradan alınır
    # Durak bilgisi hangi hattın kaydında doluysa oradan alınır
    assert deneme.turnike_cikisi is True
    # Kaynağın yazdığı tarif metni alınmaz
    assert "Turnikeden" not in str(deneme.sozluk())
    assert deneme.komsular == {"mr": ["Sahil"], "m1": ["Örnek Çarşı", "Kıyı"]}

    assert not istasyonlar["Örnek Çarşı"].mescit_var  # durum "yok"
    assert not istasyonlar["Kıyı"].mescit_var  # var ama açılmamış
    assert istasyonlar["Sahil"].dogrulama_kaynagi == "bildirim"
    assert istasyonlar["Uzak"].abdest is None


def test_istemci_ana_sayfadan_hatlari_okur_ve_bekler() -> None:
    istenen: list[str] = []
    beklemeler: list[float] = []

    def isleyici(istek: httpx.Request) -> httpx.Response:
        istenen.append(istek.url.path)
        if istek.url.path == "/ana":
            return httpx.Response(200, text=ANA_SAYFA)
        return httpx.Response(200, text=f"sayfa {istek.url.path}")

    istemci = IstasyonListesiIstemcisi(
        httpx.Client(transport=httpx.MockTransport(isleyici)),
        "http://site/",
        esleme(),
        uyu=beklemeler.append,
    )
    sayfalar = istemci.hat_sayfalari()

    assert istenen == ["/ana", "/hatlar/mr", "/hatlar/m1"]
    assert sayfalar["m1"] == "sayfa /hatlar/m1"
    assert beklemeler == [1.0, 1.0]


@pytest.mark.parametrize(
    ("isleyici", "beklenen"),
    [
        (lambda _: httpx.Response(503), "HTTP 503"),
        (lambda i: (_ for _ in ()).throw(httpx.ConnectError("yok", request=i)), "ulaşılamadı"),
    ],
)
def test_istemci_hatalari(isleyici: Any, beklenen: str) -> None:
    istemci = IstasyonListesiIstemcisi(
        httpx.Client(transport=httpx.MockTransport(isleyici)), "http://site", esleme()
    )
    with pytest.raises(DisKaynakHatasi, match=beklenen):
        istemci.hat_sayfalari()
