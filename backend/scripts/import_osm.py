"""OpenStreetMap'ten idari sınırları ve ibadet yerlerini indirir, veritabanına yükler.

İki adım:
1. İndir: Overpass API'den iki sorgu (sınırlar, ibadet yerleri); ham yanıtlar
   backend/veri/ham/osm/ altına kaydedilir.
2. Yükle: İlçe sınırları `ilceler.sinir`'e, mahalleler `mahalleler`'e, ibadet yerleri
   `dis_kaynak_kayitlari` (kaynak = osm) tablosuna yazılır.

`--ham-klasor` verilirse 1. adım atlanır; OSM'ye istek atılmaz.
Veri ODbL lisanslıdır: "© OpenStreetMap katkıcıları".

Kullanım (backend klasöründe):
    python -m scripts.import_osm --il "İstanbul" --yalnizca-indir
    python -m scripts.import_osm --ham-klasor veri/ham/osm/<klasör>
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.veritabani import motoru_getir
from app.integrations import ham_depo
from app.integrations.osm.overpass import (
    OverpassIstemcisi,
    ibadet_yeri_sorgusu,
    sinir_sorgusu,
)
from app.integrations.temel import DisKaynakHatasi

KAYNAK = "osm"


def indir(il: str) -> Path:
    klasor = ham_depo.calisma_klasoru_olustur(KAYNAK, il)
    with httpx.Client(timeout=900) as http:
        istemci = OverpassIstemcisi(http)
        print("  sınırlar indiriliyor (ilçe + mahalle, geometriyle)...")
        sinirlar = istemci.sorgula(sinir_sorgusu(il))
        ham_depo.dosya_yaz(klasor, "sinirlar", sinirlar)
        print(f"  sınır ilişkisi: {len(sinirlar['elements'])}")
        print("  ibadet yerleri indiriliyor...")
        yerler = istemci.sorgula(ibadet_yeri_sorgusu(il))
        ham_depo.dosya_yaz(klasor, "ibadet_yerleri", yerler)
        print(f"  ibadet yeri: {len(yerler['elements'])}")
    ham_depo.ust_bilgi_yaz(
        klasor,
        {
            "kaynak": KAYNAK,
            "il": il,
            "indirme_zamani": datetime.now(UTC).isoformat(),
            "lisans": "ODbL — © OpenStreetMap katkıcıları",
            "sinir_sayisi": len(sinirlar["elements"]),
            "ibadet_yeri_sayisi": len(yerler["elements"]),
            "osm_zaman_damgasi": yerler.get("osm3s", {}).get("timestamp_osm_base"),
        },
    )
    return klasor


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="OSM sınırlarını ve ibadet yerlerini yükler.")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--ham-klasor", type=Path, default=None)
    ayristirici.add_argument(
        "--yalnizca-indir", action="store_true", help="İndir ve kaydet; veritabanına yükleme"
    )
    ayristirici.add_argument("--kuru-calistirma", action="store_true")
    arg = ayristirici.parse_args()

    try:
        klasor = arg.ham_klasor or indir(arg.il)
        print(f"Ham veri: {klasor}")
        if arg.yalnizca_indir:
            return 0
        from app.services.osm_yukleme import OsmYuklemeServisi

        ust = ham_depo.ust_bilgi_oku(klasor)
        with Session(motoru_getir()) as oturum:
            rapor = OsmYuklemeServisi(oturum).calistir(
                il=str(ust["il"]),
                sinirlar=ham_depo.dosya_oku(klasor, "sinirlar"),
                ibadet_yerleri=ham_depo.dosya_oku(klasor, "ibadet_yerleri"),
                parametreler={"ham_klasor": klasor.name},
                kuru_calistirma=arg.kuru_calistirma,
            )
    except DisKaynakHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    rapor.yazdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
