"""Cami listesindeki açık adresi parçalarına ayırır: mahalle, yol, kapı numarası.

Kalıp (7 Aralık 2026, koordinatı bulunamayan 1.768 adresin analizi):
    "<Mahalle> Mahallesi <Yol adı> Sokak|Cadde|Bulvar No: <n> <İlçe> / İstanbul"
1.644'ünde kapı numarası var. Liste "Sokak/Cadde/Bulvar" yazar; OSM'de genellikle
"Sokağı/Caddesi/Bulvarı" kullanılır, bu yüzden iki yazım da üretilir.
"""

import re
from dataclasses import dataclass

from app.core.metin import tr_buyuk

_BOSLUK = re.compile(r"\s+")
_MAHALLE = re.compile(r"^(?P<mahalle>.+?)\s+(?:Mahallesi|Mah\.?|MAHALLES[İI]|MAH\.?)(?=\s|$)")
_KAPI_NO = re.compile(r"\bNo\s*[.:]*\s*[:.]?\s*(?P<no>\d+[A-Za-z]?)", re.IGNORECASE)
# liste yazımı → OSM'de yaygın yazım
_YOL_EKLERI = {
    "SOKAK": "Sokağı",
    "SOK": "Sokağı",
    "SK": "Sokağı",
    "CADDE": "Caddesi",
    "CAD": "Caddesi",
    "BULVAR": "Bulvarı",
    "BLV": "Bulvarı",
}


@dataclass(frozen=True)
class AdresParcalari:
    mahalle: str | None
    yol: str | None  # listedeki yazımıyla, ör. "Kemal Sokak"
    yol_osm_yazimi: str | None  # ör. "Kemal Sokağı"
    kapi_no: str | None


def _sondaki_ilceyi_at(adres: str, ilce: str) -> str:
    """'... No: 10 Pendik / İstanbul' → '... No: 10'"""
    desen = re.compile(
        rf"\s*{re.escape(tr_buyuk(ilce))}\s*[/\-]?\s*(?:[İI]STANBUL|[İI]ST)?\s*\.?\s*$"
    )
    buyuk = tr_buyuk(adres)
    eslesme = desen.search(buyuk)
    if eslesme:
        return adres[: eslesme.start()].strip()
    return re.sub(r"\s*/\s*[^/]*$", "", adres).strip()


def _osm_yazimi(yol: str) -> str:
    kelimeler = yol.split(" ")
    son = tr_buyuk(kelimeler[-1]).rstrip(".")
    if son in _YOL_EKLERI and len(kelimeler) > 1:
        kelimeler[-1] = _YOL_EKLERI[son]
    return " ".join(kelimeler)


def adres_parcala(adres: str, ilce: str) -> AdresParcalari:
    temiz = _BOSLUK.sub(" ", adres).strip()
    govde = _sondaki_ilceyi_at(temiz, ilce)

    kapi_no: str | None = None
    no_eslesme = _KAPI_NO.search(govde)
    if no_eslesme:
        kapi_no = no_eslesme.group("no")
        govde = govde[: no_eslesme.start()].strip()

    mahalle: str | None = None
    m = _MAHALLE.match(govde)
    if m:
        mahalle = m.group("mahalle").strip()
        govde = govde[m.end() :].strip()

    yol = govde.strip(" ,.-/") or None
    return AdresParcalari(
        mahalle=mahalle,
        yol=yol,
        yol_osm_yazimi=_osm_yazimi(yol) if yol else None,
        kapi_no=kapi_no,
    )
