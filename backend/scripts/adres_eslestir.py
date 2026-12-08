"""2C: koordinatı bulunamayan konumlar için adres → koordinat → yakındaki OSM camisi.

Ön koşullar: geokodlayıcı çalışıyor olmalı ve 2B tamamlanmış olmalı.
    docker compose --profile geokod up -d geokodlayici
    python -m scripts.koordinat_eslestir --il "İstanbul"

Kullanım (backend klasöründe):
    python -m scripts.adres_eslestir --il "İstanbul" --kuru-calistirma
    python -m scripts.adres_eslestir --il "İstanbul"

Koordinatlar 'dogrulanmadi' yazılır; yayın için scripts.koordinat_yayinla kullanılır.
"""

import argparse
import sys
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.config import ayarlari_getir
from app.core.veritabani import motoru_getir
from app.integrations.ham_depo import BACKEND_KLASORU
from app.integrations.osm.nominatim import NominatimIstemcisi
from app.integrations.temel import DisKaynakHatasi
from app.services.adres_koordinat import AdresKoordinatServisi

RAPOR_KLASORU = BACKEND_KLASORU / "veri" / "raporlar"


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="Adres ile koordinat bulur (2C).")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--kuru-calistirma", action="store_true")
    ayristirici.add_argument("--rapor-klasoru", type=Path, default=RAPOR_KLASORU)
    arg = ayristirici.parse_args()
    try:
        with httpx.Client(timeout=30) as http, Session(motoru_getir()) as oturum:
            geokod = NominatimIstemcisi(http, ayarlari_getir().nominatim_url)
            rapor = AdresKoordinatServisi(oturum, geokod).calistir(
                il=arg.il, rapor_klasoru=arg.rapor_klasoru, kuru_calistirma=arg.kuru_calistirma
            )
    except DisKaynakHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    rapor.yazdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
