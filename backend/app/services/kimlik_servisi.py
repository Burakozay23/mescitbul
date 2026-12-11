"""Giriş, kart yenileme, çıkış ve erişim kartı denetimi.

İki tür kart verilir:
- **Erişim kartı** (JWT, 15 dk): her istekte `Authorization: Bearer ...` ile gönderilir.
  Kısa ömürlüdür; çalınırsa kısa sürede işe yaramaz hâle gelir.
- **Yenileme kartı** (rastgele metin, 90 gün): yalnızca yeni kart almak için kullanılır.
  Her kullanımda yenisiyle değiştirilir ve süresi baştan başlar. Böylece uygulamayı ara ara
  açan kullanıcının oturumu hiç kapanmaz.

Çalınmış kart tespiti: Değiştirilmiş (eski) bir yenileme kartı tekrar gelirse, aynı girişten
türeyen bütün kartlar iptal edilir. Telefon aynı anda iki yenileme isteği gönderirse ikincisi
haksız yere oturumu kapatmasın diye, değiştirildikten sonraki kısa bir süre içinde gelen eski
kart yalnızca reddedilir.

Kullanıcının rolü ve hesabın açık olup olmadığı her istekte veritabanından okunur; karttaki
bilgiye güvenilmez.
"""

import hashlib
import logging
import secrets
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.orm import Session

from app.core.config import Ayarlar
from app.integrations.google_kimlik import (
    GoogleAnahtarHatasi,
    GoogleKimlikDogrulayici,
    GoogleKimlikHatasi,
)
from app.models import Kullanici, Oturum
from app.repositories.kullanici_deposu import KullaniciDeposu
from app.schemas.kimlik import KartYaniti, KullaniciYaniti
from app.services.hatalar import ServisHatasi

gunluk = logging.getLogger(__name__)

ERISIM_ALGORITMASI = "HS256"
ERISIM_YAYINCISI = "mescitbul"
ERISIM_ALICISI = "mescitbul-api"
# Değiştirilen eski kartın "eşzamanlı istek" sayılıp yalnızca reddedileceği süre
ESZAMANLI_YENILEME_PAYI = timedelta(seconds=60)


def _ozet(kart: str) -> str:
    return hashlib.sha256(kart.encode("utf-8")).hexdigest()


def _simdi() -> datetime:
    return datetime.now(UTC)


class KimlikServisi:
    def __init__(
        self,
        oturum: Session,
        ayarlar: Ayarlar,
        dogrulayici: GoogleKimlikDogrulayici,
        simdi: Callable[[], datetime] = _simdi,
    ) -> None:
        self._depo = KullaniciDeposu(oturum)
        self._ayarlar = ayarlar
        self._dogrulayici = dogrulayici
        self._simdi = simdi

    # --- giriş ---

    def google_ile_giris(self, kimlik_belgesi: str, istemci_turu: str) -> KartYaniti:
        if not self._dogrulayici.yapilandirildi_mi:
            raise ServisHatasi("GOOGLE_GIRISI_KAPALI", "Google ile giriş şu anda kullanılamıyor.")
        try:
            kimlik = self._dogrulayici.dogrula(kimlik_belgesi)
        except GoogleAnahtarHatasi as hata:
            gunluk.warning("Google açık anahtarları alınamadı: %s", hata)
            raise ServisHatasi(
                "GOOGLE_ULASILAMADI", "Google'a şu anda ulaşılamıyor; biraz sonra tekrar deneyin."
            ) from hata
        except GoogleKimlikHatasi as hata:
            gunluk.info("Google kimlik belgesi reddedildi: %s", hata)
            raise ServisHatasi(
                "GOOGLE_KIMLIGI_GECERSIZ", "Google ile giriş doğrulanamadı; tekrar deneyin."
            ) from hata

        simdi = self._simdi()
        kullanici = self._depo.google_ile_bul(kimlik.google_kimligi)
        if kullanici is None:
            kullanici = self._depo.ekle(kimlik.google_kimligi, kimlik.eposta, kimlik.ad)
        else:
            self._acik_mi(kullanici)
            # Google hesabındaki e-posta ve ad değişmiş olabilir
            kullanici.eposta = kimlik.eposta
            if kimlik.ad:
                kullanici.gorunen_ad = kimlik.ad
        kullanici.son_giris_zamani = simdi
        return self._kartlari_ver(kullanici, uuid.uuid4(), istemci_turu, simdi)

    # --- yenileme ve çıkış ---

    def yenile(self, yenileme_karti: str) -> KartYaniti:
        simdi = self._simdi()
        kayit = self._depo.oturum_bul(_ozet(yenileme_karti))
        if kayit is None:
            raise self._gecersiz_yenileme()

        if kayit.iptal_zamani is not None:
            degistirildi_mi = kayit.son_kullanim_zamani is not None
            if degistirildi_mi and simdi - kayit.iptal_zamani > ESZAMANLI_YENILEME_PAYI:
                iptal = self._depo.aileyi_iptal_et(kayit.aile_kimligi, simdi)
                self._depo.kaydet()
                gunluk.warning(
                    "Eski yenileme kartı yeniden kullanıldı; oturum ailesi iptal edildi "
                    "(kullanıcı %s, %d kart)",
                    kayit.kullanici_id,
                    iptal,
                )
            raise self._gecersiz_yenileme()

        if kayit.gecerlilik_bitisi <= simdi:
            raise self._gecersiz_yenileme()

        kullanici = self._depo.getir(kayit.kullanici_id)
        if kullanici is None:
            raise self._gecersiz_yenileme()
        self._acik_mi(kullanici)

        kayit.iptal_zamani = simdi
        kayit.son_kullanim_zamani = simdi
        return self._kartlari_ver(kullanici, kayit.aile_kimligi, kayit.istemci_turu, simdi)

    def cikis(self, yenileme_karti: str) -> None:
        """Bu cihazdaki oturumu kapatır. Bilinmeyen kart için de sessizce başarılı döner
        (çıkış her zaman tamamlanmalı; kartın var olup olmadığı dışarıya söylenmez)."""
        kayit = self._depo.oturum_bul(_ozet(yenileme_karti))
        if kayit is not None:
            self._depo.aileyi_iptal_et(kayit.aile_kimligi, self._simdi())
        self._depo.kaydet()

    # --- erişim kartı ---

    def erisim_kartindan_kullanici(self, erisim_karti: str | None) -> KullaniciYaniti:
        if not erisim_karti:
            raise ServisHatasi("GIRIS_GEREKLI", "Bu işlem için giriş yapmanız gerekiyor.")
        try:
            icerik = jwt.decode(
                erisim_karti,
                self._ayarlar.jwt_gizli_anahtar,
                algorithms=[ERISIM_ALGORITMASI],
                audience=ERISIM_ALICISI,
                issuer=ERISIM_YAYINCISI,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
            kullanici_id = uuid.UUID(str(icerik["sub"]))
        except jwt.ExpiredSignatureError as hata:
            raise ServisHatasi(
                "ERISIM_KARTI_SURESI_DOLDU", "Oturum kartının süresi doldu; yenileyin."
            ) from hata
        except (jwt.PyJWTError, ValueError) as hata:
            raise ServisHatasi("ERISIM_KARTI_GECERSIZ", "Oturum kartı geçersiz.") from hata

        kullanici = self._depo.getir(kullanici_id)
        if kullanici is None:
            raise ServisHatasi("ERISIM_KARTI_GECERSIZ", "Oturum kartı geçersiz.")
        self._acik_mi(kullanici)
        return self._kullanici_yaniti(kullanici)

    # --- yardımcılar ---

    def _kartlari_ver(
        self, kullanici: Kullanici, aile: uuid.UUID, istemci_turu: str, simdi: datetime
    ) -> KartYaniti:
        erisim_suresi = timedelta(minutes=self._ayarlar.erisim_karti_suresi_dk)
        erisim_karti = jwt.encode(
            {
                "sub": str(kullanici.id),
                "iss": ERISIM_YAYINCISI,
                "aud": ERISIM_ALICISI,
                "iat": simdi,
                "exp": simdi + erisim_suresi,
            },
            self._ayarlar.jwt_gizli_anahtar,
            algorithm=ERISIM_ALGORITMASI,
        )
        yenileme_karti = secrets.token_urlsafe(48)
        bitis = simdi + timedelta(days=self._ayarlar.yenileme_karti_suresi_gun)
        yeni: Oturum = self._depo.oturum_ekle(
            kullanici.id, _ozet(yenileme_karti), aile, istemci_turu, bitis
        )
        self._depo.kaydet()
        return KartYaniti(
            erisim_karti=erisim_karti,
            erisim_karti_suresi_sn=int(erisim_suresi.total_seconds()),
            yenileme_karti=yenileme_karti,
            yenileme_karti_bitisi=yeni.gecerlilik_bitisi,
            kullanici=self._kullanici_yaniti(kullanici),
        )

    @staticmethod
    def _kullanici_yaniti(kullanici: Kullanici) -> KullaniciYaniti:
        return KullaniciYaniti(
            id=kullanici.id,
            eposta=kullanici.eposta,
            gorunen_ad=kullanici.gorunen_ad,
            rol=kullanici.rol,
        )

    @staticmethod
    def _acik_mi(kullanici: Kullanici) -> None:
        if not kullanici.aktif_mi:
            raise ServisHatasi("HESAP_KAPALI", "Bu hesap kullanıma kapatılmış.")

    @staticmethod
    def _gecersiz_yenileme() -> ServisHatasi:
        return ServisHatasi(
            "YENILEME_KARTI_GECERSIZ", "Oturumunuz sona erdi; lütfen yeniden giriş yapın."
        )
