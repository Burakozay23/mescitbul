"""Rotaların kullandığı servis bağımlılıkları.

Rotalar veritabanını görmez: oturum burada açılır ve servise verilir. Böylece rota
dosyalarında veritabanı, model veya depo içe aktarımı olmaz (testle denetlenir).
"""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.veritabani import oturum_ac
from app.services.konum_servisi import KonumServisi
from app.services.saglik_servisi import SaglikServisi


def konum_servisi(oturum: Annotated[Session, Depends(oturum_ac)]) -> KonumServisi:
    return KonumServisi(oturum)


def saglik_servisi(oturum: Annotated[Session, Depends(oturum_ac)]) -> SaglikServisi:
    return SaglikServisi(oturum)


KonumServisiBagimliligi = Annotated[KonumServisi, Depends(konum_servisi)]
SaglikServisiBagimliligi = Annotated[SaglikServisi, Depends(saglik_servisi)]
