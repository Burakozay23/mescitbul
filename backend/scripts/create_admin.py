"""Var olan bir kullanıcıyı yönetici yapar.

API'de "kendini yönetici yap" yolu yoktur; ilk yönetici yalnızca sunucuda bu scriptle atanır.
Kullanıcının önce mobil uygulamaya veya panele Google ile en az bir kez giriş yapmış olması gerekir.

Kullanım (backend klasöründe):
    python -m scripts.create_admin ornek@gmail.com
"""

import argparse
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.veritabani import motoru_getir
from app.models import DenetimKaydi, Kullanici


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="Bir kullanıcıyı yönetici yapar.")
    ayristirici.add_argument("eposta", help="Kullanıcının Google hesabındaki e-posta adresi")
    arg = ayristirici.parse_args()

    with Session(motoru_getir()) as oturum, oturum.begin():
        kullanici = oturum.scalars(
            select(Kullanici).where(Kullanici.eposta == arg.eposta.strip().lower())
        ).one_or_none()
        if kullanici is None:
            print(f"Kullanıcı bulunamadı: {arg.eposta}. Önce Google ile giriş yapmalı.")
            return 1
        if kullanici.rol == "yonetici":
            print("Kullanıcı zaten yönetici.")
            return 0
        onceki = kullanici.rol
        kullanici.rol = "yonetici"
        oturum.add(
            DenetimKaydi(
                yapan_id=None,  # sunucu scripti
                eylem="kullanici_rol_degistir",
                varlik_turu="kullanici",
                varlik_id=str(kullanici.id),
                onceki={"rol": onceki},
                sonraki={"rol": "yonetici"},
                aciklama="scripts/create_admin.py ile atandı",
            )
        )
    print(f"{arg.eposta} artık yönetici.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
