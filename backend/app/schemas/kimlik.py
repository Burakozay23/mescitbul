"""Giriş, kart yenileme ve kullanıcı bilgisi şemaları."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class GoogleGirisIstegi(BaseModel):
    kimlik_belgesi: str = Field(
        min_length=1, max_length=4096, description="Google Sign-In'in verdiği ID token"
    )
    istemci_turu: Literal["mobil", "yonetim"] = "mobil"


class YenilemeIstegi(BaseModel):
    yenileme_karti: str = Field(min_length=1, max_length=200)


class KullaniciYaniti(BaseModel):
    id: uuid.UUID
    eposta: str
    gorunen_ad: str | None
    rol: Literal["kullanici", "yonetici"]


class KartYaniti(BaseModel):
    erisim_karti: str = Field(
        description="İsteklerde 'Authorization: Bearer <kart>' ile gönderilir"
    )
    erisim_karti_suresi_sn: int
    yenileme_karti: str = Field(
        description="Yalnızca /auth/yenile için; her kullanımda yenisi verilir, eskisi geçersizdir"
    )
    yenileme_karti_bitisi: datetime
    kart_turu: Literal["Bearer"] = "Bearer"
    kullanici: KullaniciYaniti
