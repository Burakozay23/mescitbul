"""Sağlık uç noktaları.

- /saglik        : Süreç ayakta mı? (canlılık) Veritabanına dokunmaz.
- /saglik/hazir  : İstek kabul etmeye hazır mı? Veritabanı ve PostGIS kontrol edilir.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.veritabani import oturum_ac
from app.schemas.saglik import CanlilikYaniti, HazirlikYaniti

gunluk = logging.getLogger(__name__)

yonlendirici = APIRouter(prefix="/saglik", tags=["saglik"])


@yonlendirici.get("", response_model=CanlilikYaniti)
def canlilik() -> CanlilikYaniti:
    return CanlilikYaniti(durum="calisiyor")


@yonlendirici.get(
    "/hazir",
    response_model=HazirlikYaniti,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HazirlikYaniti}},
)
def hazirlik(yanit: Response, oturum: Annotated[Session, Depends(oturum_ac)]) -> HazirlikYaniti:
    try:
        surum = oturum.execute(text("SELECT postgis_lib_version()")).scalar_one()
    except SQLAlchemyError:
        # Hata sessizce yutulmaz: günlüğe yazılır, istemciye ayrıntı verilmez
        gunluk.exception("Hazırlık kontrolü: veritabanına ulaşılamadı")
        yanit.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HazirlikYaniti(durum="hazir_degil", veritabani=False)
    return HazirlikYaniti(durum="hazir", veritabani=True, postgis_surumu=str(surum))
