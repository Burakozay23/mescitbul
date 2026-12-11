"""Google ile giriş, kart yenileme, çıkış ve oturum açmış kullanıcının bilgisi.

Rotalar yalnızca isteği servise iletir. Yetki her zaman sunucuda denetlenir; istemcinin
gönderdiği kullanıcı kimliğine veya role güvenilmez.
"""

from typing import Any

from fastapi import APIRouter, status

from app.api.bagimliliklar import GecerliKullanici, KimlikServisiBagimliligi
from app.schemas.kimlik import GoogleGirisIstegi, KartYaniti, KullaniciYaniti, YenilemeIstegi

kimlik = APIRouter(prefix="/auth", tags=["kimlik"])
ben = APIRouter(tags=["kimlik"])

_HATALAR: dict[int | str, dict[str, Any]] = {
    401: {"description": "Kimlik doğrulanamadı (application/problem+json)"},
    403: {"description": "Hesap kapalı (application/problem+json)"},
}


@kimlik.post(
    "/google",
    response_model=KartYaniti,
    responses={**_HATALAR, 503: {"description": "Google ile giriş kullanılamıyor"}},
)
def google_ile_giris(istek: GoogleGirisIstegi, servis: KimlikServisiBagimliligi) -> KartYaniti:
    """Google kimlik belgesini doğrular; ilk girişte hesabı oluşturur ve kart verir."""
    return servis.google_ile_giris(istek.kimlik_belgesi, istek.istemci_turu)


@kimlik.post("/yenile", response_model=KartYaniti, responses=_HATALAR)
def yenile(istek: YenilemeIstegi, servis: KimlikServisiBagimliligi) -> KartYaniti:
    """Yenileme kartını yenisiyle değiştirir ve yeni erişim kartı verir."""
    return servis.yenile(istek.yenileme_karti)


@kimlik.post("/cikis", status_code=status.HTTP_204_NO_CONTENT)
def cikis(istek: YenilemeIstegi, servis: KimlikServisiBagimliligi) -> None:
    """Bu cihazdaki oturumu kapatır."""
    servis.cikis(istek.yenileme_karti)


@ben.get("/ben", response_model=KullaniciYaniti, responses=_HATALAR)
def ben_bilgisi(kullanici: GecerliKullanici) -> KullaniciYaniti:
    """Oturum açmış kullanıcının bilgisi."""
    return kullanici
