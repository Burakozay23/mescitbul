"""İstasyon listesindeki mescitli istasyonları içe aktarır; koordinatı OSM'den bulur.

İki adım:
1. İndir: Hat sayfaları (yerel .env'deki ISTASYON_LISTESI_URL, yollar yerel eşleme
   dosyasından) ve OSM istasyon noktaları (Overpass). Ham yanıtlar
   backend/veri/ham/istasyon_listesi/ altına kaydedilir.
2. Yükle: Mescitli istasyonlar `konumlar` tablosuna 'dogrulanmadi' olarak yazılır.

`--ham-klasor` verilirse 1. adım atlanır; kaynağa ve OSM'ye istek atılmaz.
Ön koşul: OSM ilçe/mahalle sınırları yüklü olmalı (scripts.import_osm).

Kullanım (backend klasöründe):
    python -m scripts.import_istasyon_listesi --kuru-calistirma
    python -m scripts.import_istasyon_listesi
    python -m scripts.import_istasyon_listesi --ham-klasor veri/ham/istasyon_listesi/<klasör>
"""

import argparse
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.config import ayarlari_getir
from app.core.veritabani import motoru_getir
from app.integrations import ham_depo
from app.integrations.ham_depo import BACKEND_KLASORU
from app.integrations.istasyon_listesi.cozumle import fiziksel_istasyonlar
from app.integrations.istasyon_listesi.esleme import eslemeyi_yukle
from app.integrations.istasyon_listesi.istemci import IstasyonListesiIstemcisi
from app.integrations.osm.overpass import OverpassIstemcisi, istasyon_sorgusu
from app.integrations.temel import DisKaynakHatasi
from app.services.istasyon_aktarma import IstasyonAktarmaServisi

KAYNAK = "istasyon_listesi"
RAPOR_KLASORU = BACKEND_KLASORU / "veri" / "raporlar"
_HAT_DOSYASI = re.compile(r"^hat_([a-z0-9]+)\.json$")


def indir(il: str) -> Path:
    url = ayarlari_getir().istasyon_listesi_url
    if not url:
        raise DisKaynakHatasi("ISTASYON_LISTESI_URL yerel .env dosyasında tanımlı değil")
    klasor = ham_depo.calisma_klasoru_olustur(KAYNAK, il)
    with httpx.Client(timeout=60) as http:
        print("  Hat sayfaları indiriliyor...")
        sayfalar = IstasyonListesiIstemcisi(http, url, eslemeyi_yukle()).hat_sayfalari()
        for kod, html in sayfalar.items():
            ham_depo.dosya_yaz(klasor, f"hat_{kod}", {"hat": kod, "html": html})
        print(f"  hat sayfası: {len(sayfalar)}")
    with httpx.Client(timeout=320) as http:
        print("  OSM istasyon noktaları indiriliyor...")
        osm = OverpassIstemcisi(http).sorgula(istasyon_sorgusu(il))
        ham_depo.dosya_yaz(klasor, "osm_istasyonlari", osm)
        print(f"  OSM istasyonu: {len(osm['elements'])}")
    ham_depo.ust_bilgi_yaz(
        klasor,
        {
            "kaynak": KAYNAK,
            "il": il,
            "indirme_zamani": datetime.now(UTC).isoformat(),
            "hatlar": list(sayfalar),
            "osm_lisans": "ODbL — © OpenStreetMap katkıcıları",
            "osm_zaman_damgasi": osm.get("osm3s", {}).get("timestamp_osm_base"),
        },
    )
    return klasor


def yukle(klasor: Path, il: str, rapor_klasoru: Path, kuru_calistirma: bool) -> int:
    sayfalar: dict[str, str] = {}
    for yol in sorted(klasor.iterdir()):
        eslesme = _HAT_DOSYASI.match(yol.name)
        if eslesme:
            sayfalar[eslesme.group(1)] = str(ham_depo.dosya_oku(klasor, yol.stem)["html"])
    if not sayfalar:
        raise DisKaynakHatasi(f"{klasor} içinde hat_*.json yok")
    sira = ham_depo.ust_bilgi_oku(klasor).get("hatlar") or list(sayfalar)
    sayfalar = {s: sayfalar[s] for s in sira if s in sayfalar}
    istasyonlar = fiziksel_istasyonlar(sayfalar, eslemeyi_yukle())
    osm = ham_depo.dosya_oku(klasor, "osm_istasyonlari")["elements"]
    with Session(motoru_getir()) as oturum:
        rapor = IstasyonAktarmaServisi(oturum).calistir(
            istasyonlar,
            osm,
            il=il,
            rapor_klasoru=rapor_klasoru,
            kuru_calistirma=kuru_calistirma,
        )
    rapor.yazdir()
    return 0


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="İstasyon mescitlerini yükler.")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--ham-klasor", type=Path, default=None)
    ayristirici.add_argument("--yalnizca-indir", action="store_true")
    ayristirici.add_argument("--kuru-calistirma", action="store_true")
    ayristirici.add_argument("--rapor-klasoru", type=Path, default=RAPOR_KLASORU)
    arg = ayristirici.parse_args()
    try:
        klasor = arg.ham_klasor or indir(arg.il)
        print(f"Ham veri: {klasor}")
        if arg.yalnizca_indir:
            return 0
        return yukle(klasor, arg.il, arg.rapor_klasoru, arg.kuru_calistirma)
    except DisKaynakHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
