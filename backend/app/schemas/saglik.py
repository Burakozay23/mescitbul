from typing import Literal

from pydantic import BaseModel


class CanlilikYaniti(BaseModel):
    durum: Literal["calisiyor"]


class HazirlikYaniti(BaseModel):
    durum: Literal["hazir", "hazir_degil"]
    veritabani: bool
    postgis_surumu: str | None = None
