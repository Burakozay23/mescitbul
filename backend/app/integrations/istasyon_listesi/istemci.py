"""İstasyon listesi sayfalarını indirir.

Yalnızca içe aktarma betiği kullanır; uygulama çalışırken kaynağa istek atılmaz. Yalnızca
herkese açık hat sayfaları okunur ve istekler arasında beklenir. Adres yerel `.env`
dosyasından, sayfa yolları yerel eşleme dosyasından gelir.
"""

import time
from collections.abc import Callable

import httpx

from app.integrations.istasyon_listesi.cozumle import hat_kodlari
from app.integrations.istasyon_listesi.esleme import IstasyonEslemesi
from app.integrations.temel import DisKaynakHatasi

KULLANICI_AJANI = "MescitBul-iceaktarici/0.1"


class IstasyonListesiIstemcisi:
    def __init__(
        self,
        http: httpx.Client,
        url: str,
        esleme: IstasyonEslemesi,
        *,
        bekleme_sn: float = 1.0,
        uyu: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._url = url.rstrip("/")
        self._esleme = esleme
        self._bekleme_sn = bekleme_sn
        self._uyu = uyu

    def _sayfa(self, yol: str) -> str:
        try:
            yanit = self._http.get(f"{self._url}{yol}", headers={"User-Agent": KULLANICI_AJANI})
        except httpx.TransportError as hata:
            raise DisKaynakHatasi(f"İstasyon listesine ulaşılamadı ({yol}): {hata}") from hata
        if yanit.status_code != 200:
            raise DisKaynakHatasi(f"İstasyon listesi HTTP {yanit.status_code} ({yol})")
        return yanit.text

    def hat_sayfalari(self) -> dict[str, str]:
        """Hat kodu → sayfa HTML'i. Hat listesi ana sayfadan okunur."""
        kodlar = hat_kodlari(self._sayfa(self._esleme.ana_sayfa), self._esleme)
        sayfalar: dict[str, str] = {}
        for kod in kodlar:
            self._uyu(self._bekleme_sn)
            sayfalar[kod] = self._sayfa(self._esleme.hat_yolu.format(hat=kod))
        return sayfalar
