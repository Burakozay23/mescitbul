"""Cami listesi konumlarını OSM ibadet yeri noktalarıyla eşleştirip koordinat adayı yazar.

Ön koşul: `scripts.import_cami_listesi` ve `scripts.import_osm` çalıştırılmış olmalı.
Koordinatlar 'dogrulanmadi' olarak yazılır; haritada görünmezler.

Kullanım (backend klasöründe):
    python -m scripts.koordinat_eslestir --il "İstanbul" --kuru-calistirma
    python -m scripts.koordinat_eslestir --il "İstanbul"

Kontrol listeleri backend/veri/raporlar/ altına CSV olarak yazılır (git dışında; kaynak
verisi içerir).
"""

import argparse
import sys
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.veritabani import motoru_getir
from app.integrations.ham_depo import BACKEND_KLASORU
from app.integrations.temel import DisKaynakHatasi
from app.services.koordinat_eslestirme import KoordinatEslestirmeServisi

RAPOR_KLASORU = BACKEND_KLASORU / "veri" / "raporlar"


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="OSM ile koordinat eşleştirmesi yapar.")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--kuru-calistirma", action="store_true")
    ayristirici.add_argument("--rapor-klasoru", type=Path, default=RAPOR_KLASORU)
    arg = ayristirici.parse_args()
    try:
        with Session(motoru_getir()) as oturum:
            rapor = KoordinatEslestirmeServisi(oturum).calistir(
                il=arg.il, rapor_klasoru=arg.rapor_klasoru, kuru_calistirma=arg.kuru_calistirma
            )
    except DisKaynakHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    rapor.yazdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
