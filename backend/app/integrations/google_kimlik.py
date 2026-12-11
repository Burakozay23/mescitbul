"""Google kimlik belgesini (ID token) sunucuda doğrular.

Mobil uygulama Google ile giriş yapınca Google'ın imzaladığı bir kimlik belgesi alır ve bize
gönderir. Belgeye güvenmeden önce şunlar denetlenir (Google'ın "Verify the Google ID token on
your server side" sayfasındaki kurallar):
- İmza, Google'ın yayımladığı açık anahtarlardan biriyle atılmış olmalı (RS256).
- `aud` bizim OAuth istemci kimliklerimizden biri olmalı (başka uygulamanın belgesi geçmez).
- `iss` `accounts.google.com` ya da `https://accounts.google.com` olmalı.
- `exp` geçmemiş olmalı.
Ek olarak e-posta adresinin Google tarafından doğrulanmış olması istenir.

Google'ın açık anahtarları önbellekte tutulur; her girişte Google'a istek atılmaz.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import jwt

GOOGLE_ANAHTAR_ADRESI = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_YAYINCILARI = ("accounts.google.com", "https://accounts.google.com")
ANAHTAR_ONBELLEK_SN = 3600
ISTEK_ZAMAN_ASIMI_SN = 5
# Telefon saati ile sunucu saati arasındaki küçük farklar yüzünden geçerli belge reddedilmesin
SAAT_PAYI_SN = 30


class GoogleKimlikHatasi(Exception):
    """Belge geçersiz: imza, alıcı, yayıncı, süre veya e-posta kuralı tutmadı."""


class GoogleAnahtarHatasi(Exception):
    """Google'ın açık anahtarları alınamadı (ağ sorunu). Belgenin suçu değildir."""


@dataclass(frozen=True)
class GoogleKimligi:
    google_kimligi: str  # `sub`: Google hesabının değişmeyen kimliği
    eposta: str
    ad: str | None


AnahtarBulucu = Callable[[str], Any]


def _google_anahtar_bulucu() -> AnahtarBulucu:
    istemci = jwt.PyJWKClient(
        GOOGLE_ANAHTAR_ADRESI,
        cache_jwk_set=True,
        lifespan=ANAHTAR_ONBELLEK_SN,
        timeout=ISTEK_ZAMAN_ASIMI_SN,
    )

    def bul(belge: str) -> Any:
        return istemci.get_signing_key_from_jwt(belge).key

    return bul


class GoogleKimlikDogrulayici:
    def __init__(
        self, istemci_kimlikleri: Sequence[str], anahtar_bulucu: AnahtarBulucu | None = None
    ) -> None:
        self.istemci_kimlikleri = list(istemci_kimlikleri)
        self._anahtar_bul = anahtar_bulucu or _google_anahtar_bulucu()

    @property
    def yapilandirildi_mi(self) -> bool:
        return bool(self.istemci_kimlikleri)

    def dogrula(self, belge: str) -> GoogleKimligi:
        try:
            anahtar = self._anahtar_bul(belge)
        except jwt.PyJWKClientConnectionError as hata:
            raise GoogleAnahtarHatasi(str(hata)) from hata
        except jwt.PyJWTError as hata:
            # Biçimi bozuk belge ya da Google'ın tanımadığı anahtar kimliği (kid)
            raise GoogleKimlikHatasi(str(hata)) from hata

        try:
            icerik: dict[str, Any] = jwt.decode(
                belge,
                anahtar,
                algorithms=["RS256"],
                audience=self.istemci_kimlikleri,
                issuer=list(GOOGLE_YAYINCILARI),
                leeway=SAAT_PAYI_SN,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError as hata:
            raise GoogleKimlikHatasi(str(hata)) from hata

        eposta = icerik.get("email")
        if not isinstance(eposta, str) or not eposta:
            raise GoogleKimlikHatasi("Belgede e-posta yok")
        # Google'ın belgesindeki örnekte değer metin ("true"); JSON mantıksal değeri de kabul edilir
        if icerik.get("email_verified") not in (True, "true"):
            raise GoogleKimlikHatasi("E-posta Google tarafından doğrulanmamış")
        ad = icerik.get("name")
        return GoogleKimligi(
            google_kimligi=str(icerik["sub"]),
            eposta=eposta,
            ad=ad if isinstance(ad, str) and ad else None,
        )
