"""OpenStreetMap Overpass API istemcisi.

Yalnızca içe aktarma betiği kullanır; uygulama çalışırken OSM'ye istek atılmaz. Veri ODbL
lisanslıdır: uygulamada "© OpenStreetMap katkıcıları" atfı gösterilmelidir.

Doğrulanan yapı (7 Aralık 2026, İstanbul):
- İdari sınırlar: admin_level 4 = il, 6 = ilçe (39), 8 = mahalle (964, ad "X Mahallesi").
  Mahalle ilişkilerinde ilçe etiketi yok; ilçe sınır geometrisinden bulunur.
- İbadet yerleri: amenity=place_of_worship + religion=muslim → 2.855 öğe (çoğu bina çizimi),
  2.780'inin adı var; `out center` ile hepsinin merkez noktası geliyor.
"""

import time
from collections.abc import Callable
from typing import Any

import httpx

from app.integrations.temel import DisKaynakHatasi

VARSAYILAN_URL = "https://overpass-api.de/api/interpreter"
KULLANICI_AJANI = "MescitBul-iceaktarici/0.1"
YENIDEN_DENENEN_KODLAR = frozenset({429, 502, 503, 504})


def _il_alani(il: str) -> str:
    if '"' in il or "\\" in il:
        raise ValueError("İl adında tırnak veya ters bölü olamaz")
    return f'area["boundary"="administrative"]["admin_level"="4"]["name"="{il}"]->.il;'


def sinir_sorgusu(il: str) -> str:
    """İlçe (6) ve mahalle (8) sınırları, üye yollarının geometrisiyle birlikte."""
    return (
        "[out:json][timeout:600];"
        + _il_alani(il)
        + 'rel["boundary"="administrative"]["admin_level"~"^(6|8)$"](area.il);'
        + "out geom;"
    )


def ibadet_yeri_sorgusu(il: str) -> str:
    """Müslüman ibadet yerleri; bina çizimleri için merkez noktası döner."""
    return (
        "[out:json][timeout:300];"
        + _il_alani(il)
        + 'nwr["amenity"="place_of_worship"]["religion"="muslim"](area.il);'
        + "out center tags;"
    )


def istasyon_sorgusu(il: str) -> str:
    """Raylı sistem istasyonları (metro, Marmaray, tren). Planlanan (proposed) istasyonlar hariç.

    Doğrulanan yapı (8 Aralık 2026, İstanbul): metro `station=subway`, Marmaray `train=yes` +
    `network=Marmaray`; aynı adlı istasyonun her hattı ayrı nokta olabilir.
    """
    return (
        "[out:json][timeout:300];"
        + _il_alani(il)
        + 'nwr["railway"~"^(station|halt)$"](area.il);'
        + "out center tags;"
    )


class OverpassIstemcisi:
    def __init__(
        self,
        http: httpx.Client,
        *,
        url: str = VARSAYILAN_URL,
        deneme_sayisi: int = 4,
        bekleme_sn: float = 30.0,
        uyu: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._url = url
        self._deneme_sayisi = deneme_sayisi
        self._bekleme_sn = bekleme_sn
        self._uyu = uyu

    def sorgula(self, sorgu: str) -> dict[str, Any]:
        son_hata = ""
        for deneme in range(1, self._deneme_sayisi + 1):
            try:
                yanit = self._http.post(
                    self._url, data={"data": sorgu}, headers={"User-Agent": KULLANICI_AJANI}
                )
            except httpx.TransportError as hata:
                son_hata = f"bağlantı hatası: {hata}"
            else:
                if yanit.status_code == 200:
                    return self._coz(yanit)
                if yanit.status_code not in YENIDEN_DENENEN_KODLAR:
                    raise DisKaynakHatasi(f"Overpass HTTP {yanit.status_code}: {yanit.text[:300]}")
                son_hata = f"HTTP {yanit.status_code} (sunucu meşgul)"
            if deneme < self._deneme_sayisi:
                self._uyu(self._bekleme_sn * deneme)
        raise DisKaynakHatasi(f"Overpass {self._deneme_sayisi} denemede yanıt vermedi: {son_hata}")

    @staticmethod
    def _coz(yanit: httpx.Response) -> dict[str, Any]:
        try:
            govde = yanit.json()
        except ValueError as hata:
            raise DisKaynakHatasi("Overpass yanıtı JSON değil") from hata
        if not isinstance(govde, dict) or not isinstance(govde.get("elements"), list):
            raise DisKaynakHatasi("Overpass yanıtında 'elements' listesi yok")
        # Overpass zaman aşımında bile 200 dönüp 'remark' alanına hata yazabilir
        uyari = govde.get("remark")
        if isinstance(uyari, str) and ("error" in uyari.lower() or "timed out" in uyari.lower()):
            raise DisKaynakHatasi(f"Overpass sorgusu tamamlanamadı: {uyari}")
        return govde
