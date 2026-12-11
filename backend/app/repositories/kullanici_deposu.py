"""Kullanıcı ve oturum (yenileme kartı) kayıtları.

Yenileme kartının kendisi saklanmaz; yalnızca SHA-256 özeti saklanır. Veritabanı sızsa bile
kartlar kullanılamaz.
"""

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Kullanici, Oturum


class KullaniciDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def getir(self, kullanici_id: uuid.UUID) -> Kullanici | None:
        return self._oturum.get(Kullanici, kullanici_id)

    def google_ile_bul(self, google_kimligi: str) -> Kullanici | None:
        return self._oturum.scalars(
            select(Kullanici).where(Kullanici.google_kimligi == google_kimligi)
        ).one_or_none()

    def ekle(self, google_kimligi: str, eposta: str, gorunen_ad: str | None) -> Kullanici:
        kullanici = Kullanici(google_kimligi=google_kimligi, eposta=eposta, gorunen_ad=gorunen_ad)
        self._oturum.add(kullanici)
        self._oturum.flush()
        return kullanici

    def oturum_ekle(
        self,
        kullanici_id: uuid.UUID,
        token_ozeti: str,
        aile_kimligi: uuid.UUID,
        istemci_turu: str,
        gecerlilik_bitisi: datetime,
    ) -> Oturum:
        kayit = Oturum(
            kullanici_id=kullanici_id,
            token_ozeti=token_ozeti,
            aile_kimligi=aile_kimligi,
            istemci_turu=istemci_turu,
            gecerlilik_bitisi=gecerlilik_bitisi,
        )
        self._oturum.add(kayit)
        self._oturum.flush()
        return kayit

    def oturum_bul(self, token_ozeti: str) -> Oturum | None:
        """Kartı kilitleyerek bulur: aynı kart aynı anda iki kez yenilenemesin."""
        return self._oturum.scalars(
            select(Oturum).where(Oturum.token_ozeti == token_ozeti).with_for_update()
        ).one_or_none()

    def aileyi_iptal_et(self, aile_kimligi: uuid.UUID, zaman: datetime) -> int:
        """Bir girişten türeyen tüm kartları iptal eder; iptal edilen satır sayısını döner."""
        sonuc = self._oturum.execute(
            update(Oturum)
            .where(Oturum.aile_kimligi == aile_kimligi, Oturum.iptal_zamani.is_(None))
            .values(iptal_zamani=zaman)
        )
        return int(getattr(sonuc, "rowcount", 0) or 0)

    def kaydet(self) -> None:
        self._oturum.commit()
