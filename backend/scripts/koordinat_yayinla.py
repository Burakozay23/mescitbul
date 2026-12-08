"""OSM eşleştirmesiyle bulunan koordinatları onaylanan eşiğe göre haritada görünür yapar.

Her çalıştırma silinemeyen denetim kaydına yazılır.

Kullanım (backend klasöründe):
    python -m scripts.koordinat_yayinla --esik 65 --liste-dogrula --kuru-calistirma
    python -m scripts.koordinat_yayinla --il "İstanbul" --esik 65 --liste-dogrula
    python -m scripts.koordinat_yayinla --esik 65 --istasyon-dogrula   # istasyon mescitleri
    python -m scripts.koordinat_yayinla --il "İstanbul" --geri-al       # yayından kaldır
"""

import argparse
import sys

from sqlalchemy.orm import Session

from app.core.veritabani import motoru_getir
from app.integrations.temel import DisKaynakHatasi
from app.services.koordinat_yayinlama import KoordinatYayinlamaServisi


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="Koordinatları haritada yayınlar.")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--esik", type=int, help="Yayınlanacak en düşük güven puanı (0–100)")
    ayristirici.add_argument(
        "--liste-dogrula",
        action="store_true",
        help="Cami listesi kaynaklı kayıtları 'var olduğu doğrulanmış' say",
    )
    ayristirici.add_argument(
        "--istasyon-dogrula",
        action="store_true",
        help="İstasyon mescitlerini 'var olduğu doğrulanmış' say (kullanıcı onayıyla)",
    )
    ayristirici.add_argument("--geri-al", action="store_true", help="OSM yayınını geri al")
    ayristirici.add_argument("--kuru-calistirma", action="store_true")
    arg = ayristirici.parse_args()

    if not arg.geri_al and arg.esik is None:
        ayristirici.error("--esik gerekli (veya --geri-al)")
    try:
        with Session(motoru_getir()) as oturum:
            servis = KoordinatYayinlamaServisi(oturum)
            if arg.geri_al:
                rapor = servis.geri_al(il=arg.il, kuru_calistirma=arg.kuru_calistirma)
            else:
                rapor = servis.yayinla(
                    il=arg.il,
                    esik=arg.esik,
                    liste_kayitlarini_dogrula=arg.liste_dogrula,
                    istasyon_kayitlarini_dogrula=arg.istasyon_dogrula,
                    kuru_calistirma=arg.kuru_calistirma,
                )
    except (DisKaynakHatasi, ValueError) as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    rapor.yazdir()
    return 0


if __name__ == "__main__":
    sys.exit(main())
