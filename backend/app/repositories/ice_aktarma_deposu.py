"""Dış kaynak içe aktarma işlemlerinin veritabanı erişimi."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.metin import tr_normalize
from app.models import (
    DisKaynakKaydi,
    Il,
    Ilce,
    Konum,
    KonumOzellikDegeri,
    OzellikTanimi,
    SenkronizasyonCalismasi,
    SenkronizasyonSorunu,
    TesisTuru,
)


class IceAktarmaDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def il_kimligi(self, il_adi: str) -> int | None:
        aranan = tr_normalize(il_adi)
        for il in self._oturum.scalars(select(Il)):
            if tr_normalize(il.ad) == aranan:
                return il.id
        return None

    def ilce_haritasi(self, il_id: int) -> dict[str, uuid.UUID]:
        """Normalleştirilmiş ilçe adı (ve alternatif adları) → ilçe kimliği."""
        harita: dict[str, uuid.UUID] = {}
        for ilce in self._oturum.scalars(select(Ilce).where(Ilce.il_id == il_id)):
            for ad in (ilce.ad, *ilce.alternatif_adlar):
                harita[tr_normalize(ad)] = ilce.id
        return harita

    def ilce_adlari(self, il_id: int) -> dict[uuid.UUID, str]:
        return {i.id: i.ad for i in self._oturum.scalars(select(Ilce).where(Ilce.il_id == il_id))}

    def tesis_turu_kimligi(self, anahtar: str) -> int:
        kimlik = self._oturum.scalar(select(TesisTuru.id).where(TesisTuru.anahtar == anahtar))
        if kimlik is None:
            raise LookupError(f"Tesis türü bulunamadı: {anahtar}")
        return kimlik

    def ozellik_kimlikleri(self) -> dict[str, int]:
        return {o.anahtar: o.id for o in self._oturum.scalars(select(OzellikTanimi))}

    def calisma_olustur(self, kaynak: str, parametreler: dict[str, Any]) -> SenkronizasyonCalismasi:
        calisma = SenkronizasyonCalismasi(id=uuid.uuid4(), kaynak=kaynak, parametreler=parametreler)
        self._oturum.add(calisma)
        self._oturum.flush()
        return calisma

    def dis_kayitlari(self, kaynak: str) -> dict[str, DisKaynakKaydi]:
        return {
            k.dis_kimlik: k
            for k in self._oturum.scalars(
                select(DisKaynakKaydi).where(DisKaynakKaydi.kaynak == kaynak)
            )
        }

    def konum(self, konum_id: uuid.UUID) -> Konum | None:
        return self._oturum.get(Konum, konum_id)

    def ozellik_degerleri(self, konum_id: uuid.UUID) -> dict[int, KonumOzellikDegeri]:
        return {
            d.ozellik_tanimi_id: d
            for d in self._oturum.scalars(
                select(KonumOzellikDegeri).where(KonumOzellikDegeri.konum_id == konum_id)
            )
        }

    def ekle(self, nesne: object) -> None:
        self._oturum.add(nesne)

    def sorun_ekle(
        self,
        calisma_id: uuid.UUID,
        sorun_turu: str,
        ayrinti: dict[str, Any],
        dis_kimlik: str | None = None,
    ) -> None:
        self._oturum.add(
            SenkronizasyonSorunu(
                calisma_id=calisma_id,
                dis_kimlik=dis_kimlik,
                sorun_turu=sorun_turu,
                ayrinti=ayrinti,
            )
        )
