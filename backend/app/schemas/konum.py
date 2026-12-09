"""Konum, bölge ve sözlük uç noktalarının yanıt şemaları."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class KonumOzeti(BaseModel):
    """Harita iğnesi ve liste satırı için gereken bilgi."""

    id: uuid.UUID
    ad: str
    ibadet_yeri_turu: Literal["cami", "mescit"]
    tesis_turu: str = Field(description="Tesis türü anahtarı, ör. metro_istasyonu")
    bina_adi: str | None
    ilce: str
    mahalle: str | None
    enlem: float
    boylam: float
    ozellikler: list[str] = Field(description="Değeri 'evet' olan özelliklerin anahtarları")
    dogrulandi_mi: bool = Field(
        description="Kayıt ve koordinatı doğrulandı (haritada 'Doğrulandı' etiketi)"
    )
    mesafe_m: float | None = Field(
        default=None, description="Yalnızca /konumlar/yakin yanıtında: metre cinsinden"
    )


class KonumListesi(BaseModel):
    konumlar: list[KonumOzeti]
    kirpildi: bool = Field(
        description="Sonuç üst sınıra ulaştı; daha fazlası var (istemci yakınlaştırma isteyebilir)"
    )


class OzellikDegeri(BaseModel):
    anahtar: str
    etiket: str
    veri_tipi: str
    deger: Any
    dogrulandi_mi: bool


class KonumDetayi(KonumOzeti):
    il: str
    adres: str | None
    kat: str | None
    tarif: str | None
    aciklama: str | None
    ozellik_degerleri: list[OzellikDegeri]
    guncellenme_zamani: datetime


class SinirKutusu(BaseModel):
    bati: float
    guney: float
    dogu: float
    kuzey: float


class Bolge(BaseModel):
    tur: Literal["il", "ilce"]
    id: str
    ad: str
    il: str | None = Field(description="İlçe için bağlı olduğu il; il için boş")
    sinir_kutusu: SinirKutusu | None = Field(
        description="Haritayı bu kutuya sığdırmak için; sınır verisi yoksa boş"
    )


class TesisTuruYaniti(BaseModel):
    anahtar: str
    etiket: str


class OzellikTanimiYaniti(BaseModel):
    anahtar: str
    etiket: str
    veri_tipi: str
    filtrelenebilir_mi: bool
