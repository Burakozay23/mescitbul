"""Testler için uydurma Google kimlik belgeleri.

Gerçek Google'a istek atılmaz: belgeler testte üretilen bir RSA anahtarıyla imzalanır ve
doğrulayıcıya bu anahtarın açık yarısı verilir.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from app.integrations.google_kimlik import GoogleKimlikDogrulayici

ISTEMCI_KIMLIGI = "test-istemcisi.apps.googleusercontent.com"

ANAHTAR = rsa.generate_private_key(public_exponent=65537, key_size=2048)
YABANCI_ANAHTAR = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def belge(anahtar: rsa.RSAPrivateKey = ANAHTAR, **degisiklik: Any) -> str:
    """Geçerli bir Google kimlik belgesi; alanlar `degisiklik` ile değiştirilebilir
    (değeri None olan alan belgeden çıkarılır)."""
    simdi = datetime.now(UTC)
    icerik: dict[str, Any] = {
        "iss": "https://accounts.google.com",
        "aud": ISTEMCI_KIMLIGI,
        "sub": "110000000000000000001",
        "email": "deneme@example.com",
        "email_verified": True,
        "name": "Deneme Kullanıcı",
        "iat": simdi,
        "exp": simdi + timedelta(hours=1),
    }
    icerik.update(degisiklik)
    icerik = {k: v for k, v in icerik.items() if v is not None}
    return jwt.encode(icerik, anahtar, algorithm="RS256", headers={"kid": "test"})


def dogrulayici(
    istemci_kimlikleri: tuple[str, ...] = (ISTEMCI_KIMLIGI,),
) -> GoogleKimlikDogrulayici:
    return GoogleKimlikDogrulayici(
        istemci_kimlikleri, anahtar_bulucu=lambda _: ANAHTAR.public_key()
    )
