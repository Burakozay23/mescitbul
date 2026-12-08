"""MetroMescit sayfalarını indirir.

Yalnızca içe aktarma betiği kullanır; uygulama çalışırken siteye istek atılmaz.
robots.txt (8 Aralık 2026): sayfalar serbest, `/api/` yasak → yalnızca herkese açık hat
sayfaları okunur, istekler arasında beklenir.
"""

import time
from collections.abc import Callable

import httpx

from app.integrations.metromescit.cozumle import hat_sluglari
from app.integrations.temel import DisKaynakHatasi

KULLANICI_AJANI = "MescitBul-iceaktarici/0.1"


class MetroMescitIstemcisi:
    def __init__(
        self,
        http: httpx.Client,
        url: str,
        *,
        bekleme_sn: float = 1.0,
        uyu: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._url = url.rstrip("/")
        self._bekleme_sn = bekleme_sn
        self._uyu = uyu

    def _sayfa(self, yol: str) -> str:
        try:
            yanit = self._http.get(f"{self._url}{yol}", headers={"User-Agent": KULLANICI_AJANI})
        except httpx.TransportError as hata:
            raise DisKaynakHatasi(f"MetroMescit'e ulaşılamadı ({yol}): {hata}") from hata
        if yanit.status_code != 200:
            raise DisKaynakHatasi(f"MetroMescit HTTP {yanit.status_code} ({yol})")
        return yanit.text

    def hat_sayfalari(self) -> dict[str, str]:
        """Hat slug'ı → sayfa HTML'i. Hat listesi ana sayfadan okunur."""
        sluglar = hat_sluglari(self._sayfa("/tr"))
        sayfalar: dict[str, str] = {}
        for slug in sluglar:
            self._uyu(self._bekleme_sn)
            sayfalar[slug] = self._sayfa(f"/tr/hat/{slug}")
        return sayfalar
