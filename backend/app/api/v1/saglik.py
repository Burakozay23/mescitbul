"""Sağlık uç noktaları.

- /saglik        : Süreç ayakta mı? (canlılık) Veritabanına dokunmaz.
- /saglik/hazir  : İstek kabul etmeye hazır mı? Veritabanı ve PostGIS kontrol edilir.
"""

from fastapi import APIRouter, Response, status

from app.api.bagimliliklar import SaglikServisiBagimliligi
from app.schemas.saglik import CanlilikYaniti, HazirlikYaniti

yonlendirici = APIRouter(prefix="/saglik", tags=["saglik"])


@yonlendirici.get("", response_model=CanlilikYaniti)
def canlilik() -> CanlilikYaniti:
    return CanlilikYaniti(durum="calisiyor")


@yonlendirici.get(
    "/hazir",
    response_model=HazirlikYaniti,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HazirlikYaniti}},
)
def hazirlik(yanit: Response, servis: SaglikServisiBagimliligi) -> HazirlikYaniti:
    surum = servis.postgis_surumu()
    if surum is None:
        yanit.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HazirlikYaniti(durum="hazir_degil", veritabani=False)
    return HazirlikYaniti(durum="hazir", veritabani=True, postgis_surumu=surum)
