from fastapi import APIRouter

from app.api.v1 import kimlik, konumlar, saglik

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(saglik.yonlendirici)
api_v1.include_router(konumlar.konumlar)
api_v1.include_router(konumlar.bolgeler)
api_v1.include_router(konumlar.sozlukler)
api_v1.include_router(kimlik.kimlik)
api_v1.include_router(kimlik.ben)
