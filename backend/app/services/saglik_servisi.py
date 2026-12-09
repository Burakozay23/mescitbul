"""Hazırlık kontrolü: veritabanı ve PostGIS erişilebilir mi?"""

import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.repositories.sozluk_deposu import SozlukDeposu

gunluk = logging.getLogger(__name__)


class SaglikServisi:
    def __init__(self, oturum: Session) -> None:
        self._depo = SozlukDeposu(oturum)

    def postgis_surumu(self) -> str | None:
        """PostGIS sürümü; veritabanına ulaşılamazsa None (hata günlüğe yazılır)."""
        try:
            return self._depo.postgis_surumu()
        except SQLAlchemyError:
            # Hata sessizce yutulmaz: günlüğe yazılır, istemciye ayrıntı verilmez
            gunluk.exception("Hazırlık kontrolü: veritabanına ulaşılamadı")
            return None
