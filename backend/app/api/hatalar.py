"""Hataları RFC 9457 biçiminde (`application/problem+json`) döndürür.

Her hata yanıtında makine için `kod`, kullanıcı için Türkçe `detail` bulunur:
    {"type": "about:blank", "title": "...", "status": 422, "kod": "ALAN_COK_BUYUK",
     "detail": "Görünen alan çok büyük; lütfen yakınlaştırın."}
"""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.services.hatalar import ServisHatasi

gunluk = logging.getLogger(__name__)

PROBLEM_TURU = "application/problem+json"

# Servis hata kodu → HTTP durumu. Listede olmayan kod 400 döner.
DURUM_KODLARI: dict[str, int] = {
    "KONUM_BULUNAMADI": status.HTTP_404_NOT_FOUND,
    "ALAN_COK_BUYUK": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "GECERSIZ_ALAN": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "ARAMA_COK_KISA": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "BILINMEYEN_OZELLIK": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "BILINMEYEN_TESIS_TURU": status.HTTP_422_UNPROCESSABLE_CONTENT,
    "GIRIS_GEREKLI": status.HTTP_401_UNAUTHORIZED,
    "ERISIM_KARTI_GECERSIZ": status.HTTP_401_UNAUTHORIZED,
    "ERISIM_KARTI_SURESI_DOLDU": status.HTTP_401_UNAUTHORIZED,
    "GOOGLE_KIMLIGI_GECERSIZ": status.HTTP_401_UNAUTHORIZED,
    "YENILEME_KARTI_GECERSIZ": status.HTTP_401_UNAUTHORIZED,
    "HESAP_KAPALI": status.HTTP_403_FORBIDDEN,
    "GOOGLE_GIRISI_KAPALI": status.HTTP_503_SERVICE_UNAVAILABLE,
    "GOOGLE_ULASILAMADI": status.HTTP_503_SERVICE_UNAVAILABLE,
}

_BASLIKLAR = {
    400: "Geçersiz istek",
    401: "Kimlik doğrulanamadı",
    403: "Yetki yok",
    404: "Bulunamadı",
    405: "Yönteme izin verilmiyor",
    422: "İstek işlenemedi",
    500: "Sunucu hatası",
    503: "Hizmet kullanılamıyor",
}


def problem(
    durum: int, kod: str, detay: str, basliklar: dict[str, str] | None = None, **ek: Any
) -> JSONResponse:
    govde = {
        "type": "about:blank",
        "title": _BASLIKLAR.get(durum, "Hata"),
        "status": durum,
        "kod": kod,
        "detail": detay,
        **ek,
    }
    return JSONResponse(
        jsonable_encoder(govde), status_code=durum, media_type=PROBLEM_TURU, headers=basliklar
    )


async def _servis_hatasi(_: Request, hata: Exception) -> JSONResponse:
    if not isinstance(hata, ServisHatasi):
        raise hata
    durum = DURUM_KODLARI.get(hata.kod, status.HTTP_400_BAD_REQUEST)
    # RFC 9110: 401 yanıtı hangi kimlik doğrulama yönteminin beklendiğini söylemeli
    basliklar = {"WWW-Authenticate": "Bearer"} if durum == status.HTTP_401_UNAUTHORIZED else None
    return problem(durum, hata.kod, hata.detay, basliklar)


async def _dogrulama_hatasi(_: Request, hata: Exception) -> JSONResponse:
    if not isinstance(hata, RequestValidationError):
        raise hata
    alanlar = [
        {"alan": ".".join(str(p) for p in h.get("loc", ())), "mesaj": h.get("msg", "")}
        for h in hata.errors()
    ]
    return problem(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "GECERSIZ_ISTEK",
        "İstekteki bazı değerler geçersiz.",
        hatalar=alanlar,
    )


async def _http_hatasi(_: Request, hata: Exception) -> JSONResponse:
    if not isinstance(hata, StarletteHTTPException):
        raise hata
    kod = {404: "BULUNAMADI", 405: "YONTEM_DESTEKLENMIYOR"}.get(hata.status_code, "HTTP_HATASI")
    return problem(hata.status_code, kod, str(hata.detail))


async def _beklenmeyen_hata(_: Request, hata: Exception) -> JSONResponse:
    # Hata sessizce yutulmaz: ayrıntı günlüğe yazılır, istemciye iç bilgi verilmez
    gunluk.exception("Beklenmeyen hata", exc_info=hata)
    return problem(
        status.HTTP_500_INTERNAL_SERVER_ERROR, "SUNUCU_HATASI", "Beklenmeyen bir hata oluştu."
    )


def hata_isleyicilerini_ekle(uygulama: FastAPI) -> None:
    uygulama.add_exception_handler(ServisHatasi, _servis_hatasi)
    uygulama.add_exception_handler(RequestValidationError, _dogrulama_hatasi)
    uygulama.add_exception_handler(StarletteHTTPException, _http_hatasi)
    uygulama.add_exception_handler(Exception, _beklenmeyen_hata)
