"""Herkese açık konum, bölge ve sözlük uç noktaları.

Rotalar yalnızca isteği alır ve servise iletir; iş kuralı ve veritabanı erişimi yoktur.
Yalnızca yayındaki (herkese açık) konumlar döner.
"""

import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Path, Query

from app.api.bagimliliklar import KonumServisiBagimliligi
from app.schemas.konum import (
    Bolge,
    KonumDetayi,
    KonumListesi,
    OzellikTanimiYaniti,
    TesisTuruYaniti,
)

konumlar = APIRouter(prefix="/konumlar", tags=["konumlar"])
bolgeler = APIRouter(prefix="/bolgeler", tags=["bolgeler"])
sozlukler = APIRouter(tags=["sozlukler"])

Enlem = Annotated[float, Query(ge=-90, le=90, description="Enlem (WGS84)")]
Boylam = Annotated[float, Query(ge=-180, le=180, description="Boylam (WGS84)")]
Tur = Annotated[
    Literal["cami", "mescit"] | None, Query(description="Yalnızca cami ya da yalnızca mescit")
]
TesisTuru = Annotated[str | None, Query(max_length=50, description="Tesis türü anahtarı")]
Ozellik = Annotated[
    list[str] | None,
    Query(max_length=10, description="Hepsi 'evet' olmalı, ör. ?ozellik=kadinlar_bolumu"),
]

_HATALAR: dict[int | str, dict[str, Any]] = {
    422: {"description": "Geçersiz istek (application/problem+json)"}
}


@konumlar.get("/yakin", response_model=KonumListesi, responses=_HATALAR)
def yakin(
    servis: KonumServisiBagimliligi,
    enlem: Enlem,
    boylam: Boylam,
    yaricap_m: Annotated[float, Query(gt=0, le=50_000, description="Metre")] = 5_000,
    adet: Annotated[int, Query(ge=1, le=100)] = 20,
    tur: Tur = None,
    tesis_turu: TesisTuru = None,
    ozellik: Ozellik = None,
) -> KonumListesi:
    """Yarıçap içindeki konumlar, yakından uzağa (`mesafe_m` ile)."""
    return servis.yakin(enlem, boylam, yaricap_m, adet, servis.suzgec(tur, tesis_turu, ozellik))


@konumlar.get("/alan", response_model=KonumListesi, responses=_HATALAR)
def alan(
    servis: KonumServisiBagimliligi,
    bati: Boylam,
    guney: Enlem,
    dogu: Boylam,
    kuzey: Enlem,
    tur: Tur = None,
    tesis_turu: TesisTuru = None,
    ozellik: Ozellik = None,
) -> KonumListesi:
    """Haritada görünen dikdörtgendeki konumlar (en fazla 500; köşegen en fazla 50 km)."""
    return servis.alan(bati, guney, dogu, kuzey, servis.suzgec(tur, tesis_turu, ozellik))


@konumlar.get("/ara", response_model=KonumListesi, responses=_HATALAR)
def ara(
    servis: KonumServisiBagimliligi,
    q: Annotated[str, Query(min_length=1, max_length=100, description="Aranan metin")],
    adet: Annotated[int, Query(ge=1, le=50)] = 20,
    tur: Tur = None,
    tesis_turu: TesisTuru = None,
    ozellik: Ozellik = None,
) -> KonumListesi:
    """Ad, bina, mahalle, adres ve ilçede Türkçe karakterlere duyarsız arama."""
    return servis.ara(q, adet, servis.suzgec(tur, tesis_turu, ozellik))


@konumlar.get(
    "/{konum_id}",
    response_model=KonumDetayi,
    responses={404: {"description": "Konum bulunamadı veya yayında değil"}},
)
def detay(servis: KonumServisiBagimliligi, konum_id: Annotated[uuid.UUID, Path()]) -> KonumDetayi:
    return servis.detay(konum_id)


@bolgeler.get("/ara", response_model=list[Bolge], responses=_HATALAR)
def bolge_ara(
    servis: KonumServisiBagimliligi,
    q: Annotated[str, Query(min_length=1, max_length=100)],
) -> list[Bolge]:
    """İl veya ilçe adıyla arama; haritayı götürmek için sınır kutusu döner."""
    return servis.bolge_ara(q)


@sozlukler.get("/tesis-turleri", response_model=list[TesisTuruYaniti])
def tesis_turleri(servis: KonumServisiBagimliligi) -> list[TesisTuruYaniti]:
    return servis.tesis_turleri()


@sozlukler.get("/ozellik-tanimlari", response_model=list[OzellikTanimiYaniti])
def ozellik_tanimlari(servis: KonumServisiBagimliligi) -> list[OzellikTanimiYaniti]:
    return servis.ozellik_tanimlari()
