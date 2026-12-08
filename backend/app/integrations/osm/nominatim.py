"""Kendi barındırdığımız Nominatim (adres → koordinat) istemcisi.

Ortak nominatim.openstreetmap.org sunucusu KULLANILMAZ: toplu sorguya izin vermez.

Doğrulanan yanıt alanları (8 Aralık 2026, Türkiye verisi, `format=jsonv2&addressdetails=1`):
- `lat`, `lon` metin olarak gelir; `place_rank` 26 = sokak, 30 = bina/kapı.
- `address.town` ilçe adıdır (39 ilçeden 29 sonucun 28'inde ilçe adı burada).
- `address.suburb` mahalle adıdır ("Ayazağa Mahallesi"); bazen `neighbourhood`/`quarter`.
- Yapılandırılmış aramada sokak OSM yazımıyla ("Kemal Sokağı") 40 adreste 30 sonuç verdi;
  Diyanet yazımıyla ("Kemal Sokak") yalnızca 5. Serbest metin araması 1.
- Türkiye verisinde kapı numarası çok eksik: sonuçların neredeyse tamamı sokak düzeyinde.
"""

from dataclasses import dataclass
from typing import Any

import httpx

from app.integrations.temel import DisKaynakHatasi

MAHALLE_ANAHTARLARI = ("suburb", "neighbourhood", "quarter")


@dataclass(frozen=True)
class GeokodSonucu:
    enlem: float
    boylam: float
    place_rank: int
    ilce: str | None
    mahalle: str | None
    yol: str | None
    osm: str | None  # ör. "way/170989002"

    @property
    def hassasiyet(self) -> str | None:
        """'ev' (bina/kapı), 'yol' (sokak) veya kullanılamayacak kadar kaba (None)."""
        if self.place_rank >= 30:
            return "ev"
        if self.place_rank >= 26:
            return "yol"
        return None


def sonucu_coz(oge: dict[str, Any]) -> GeokodSonucu:
    try:
        adres: dict[str, str] = oge.get("address") or {}
        return GeokodSonucu(
            enlem=float(oge["lat"]),
            boylam=float(oge["lon"]),
            place_rank=int(oge.get("place_rank", 0)),
            ilce=adres.get("town"),
            mahalle=next((adres[k] for k in MAHALLE_ANAHTARLARI if adres.get(k)), None),
            yol=adres.get("road"),
            osm=(
                f"{oge['osm_type']}/{oge['osm_id']}"
                if oge.get("osm_type") and oge.get("osm_id")
                else None
            ),
        )
    except (KeyError, TypeError, ValueError) as hata:
        raise DisKaynakHatasi(f"Nominatim yanıtı beklenen biçimde değil: {hata}") from hata


class NominatimIstemcisi:
    def __init__(self, http: httpx.Client, url: str) -> None:
        self._http = http
        self._url = url.rstrip("/")

    def yapili_ara(self, sokak: str, ilce: str, il: str) -> GeokodSonucu | None:
        """Yapılandırılmış arama: sokak (+ kapı no), ilçe, il. Sonuç yoksa None."""
        try:
            yanit = self._http.get(
                f"{self._url}/search",
                params={
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "limit": 1,
                    "countrycodes": "tr",
                    "street": sokak,
                    "county": ilce,
                    "city": il,
                },
            )
        except httpx.TransportError as hata:
            raise DisKaynakHatasi(
                f"Geokodlayıcıya ulaşılamadı ({self._url}). Çalışıyor mu? "
                "docker compose --profile geokod up -d geokodlayici"
            ) from hata
        if yanit.status_code != 200:
            raise DisKaynakHatasi(f"Nominatim HTTP {yanit.status_code}: {yanit.text[:200]}")
        govde = yanit.json()
        if not isinstance(govde, list):
            raise DisKaynakHatasi("Nominatim yanıtı bir liste değil")
        return sonucu_coz(govde[0]) if govde else None
