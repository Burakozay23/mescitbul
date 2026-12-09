"""MescitBul API giriş noktası.

Geliştirme:  uvicorn app.main:uygulama --reload
Belgeler:    http://localhost:8000/docs (yalnızca üretim dışı ortamlarda)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.hatalar import hata_isleyicilerini_ekle
from app.api.v1.yonlendirici import api_v1
from app.core.config import ayarlari_getir


def uygulama_olustur() -> FastAPI:
    ayarlar = ayarlari_getir()
    uretim_mi = ayarlar.ortam == "uretim"

    uygulama = FastAPI(
        title="MescitBul API",
        version="0.1.0",
        # Üretimde etkileşimli belgeler kapalı; OpenAPI şeması panel için derleme sırasında üretilir
        docs_url=None if uretim_mi else "/docs",
        redoc_url=None,
        openapi_url=None if uretim_mi else "/openapi.json",
    )

    # CORS yalnızca yönetim paneli için. Mobil uygulama CORS'a tabi değildir.
    uygulama.add_middleware(
        CORSMiddleware,
        allow_origins=ayarlar.cors_kaynak_listesi,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    hata_isleyicilerini_ekle(uygulama)
    uygulama.include_router(api_v1)
    return uygulama


uygulama = uygulama_olustur()
