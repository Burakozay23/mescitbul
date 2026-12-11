"""Rotaların kullandığı servis bağımlılıkları.

Rotalar veritabanını görmez: oturum burada açılır ve servise verilir. Böylece rota
dosyalarında veritabanı, model veya depo içe aktarımı olmaz (testle denetlenir).
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import ayarlari_getir
from app.core.veritabani import oturum_ac
from app.integrations.google_kimlik import GoogleKimlikDogrulayici
from app.schemas.kimlik import KullaniciYaniti
from app.services.kimlik_servisi import KimlikServisi
from app.services.konum_servisi import KonumServisi
from app.services.saglik_servisi import SaglikServisi

# auto_error=False: başlık yoksa FastAPI'nin kendi 403'ü yerine bizim 401 problem yanıtımız döner
_bearer = HTTPBearer(auto_error=False, description="Erişim kartı (/auth/google yanıtından)")


def konum_servisi(oturum: Annotated[Session, Depends(oturum_ac)]) -> KonumServisi:
    return KonumServisi(oturum)


def saglik_servisi(oturum: Annotated[Session, Depends(oturum_ac)]) -> SaglikServisi:
    return SaglikServisi(oturum)


@lru_cache
def google_dogrulayici() -> GoogleKimlikDogrulayici:
    """Tek örnek: Google'ın açık anahtarları bu nesnenin önbelleğinde tutulur."""
    return GoogleKimlikDogrulayici(ayarlari_getir().google_istemci_kimlik_listesi)


def kimlik_servisi(
    oturum: Annotated[Session, Depends(oturum_ac)],
    dogrulayici: Annotated[GoogleKimlikDogrulayici, Depends(google_dogrulayici)],
) -> KimlikServisi:
    return KimlikServisi(oturum, ayarlari_getir(), dogrulayici)


KonumServisiBagimliligi = Annotated[KonumServisi, Depends(konum_servisi)]
SaglikServisiBagimliligi = Annotated[SaglikServisi, Depends(saglik_servisi)]
KimlikServisiBagimliligi = Annotated[KimlikServisi, Depends(kimlik_servisi)]


def gecerli_kullanici(
    servis: KimlikServisiBagimliligi,
    yetki: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> KullaniciYaniti:
    """Giriş zorunlu uç noktalar için: kart yoksa veya geçersizse 401 döner."""
    return servis.erisim_kartindan_kullanici(yetki.credentials if yetki else None)


GecerliKullanici = Annotated[KullaniciYaniti, Depends(gecerli_kullanici)]
