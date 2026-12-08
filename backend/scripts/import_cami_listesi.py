"""Cami listesini içe aktarır.

İki adım:
1. İndir: Kaynaktan sayfa sayfa okur, ham yanıtları backend/veri/ham/ altına kaydeder.
2. İşle: Kaydedilmiş ham veriyi normalleştirip veritabanına yazar.

`--ham-klasor` verilirse 1. adım atlanır; kaynağa hiç istek atılmaz.
Gereken yerel ayarlar: `.env` (CAMI_LISTESI_*) ve alan eşleme dosyası (veri/yerel/).

Kullanım (backend klasöründe):
    python -m scripts.import_cami_listesi --il "İstanbul" --kuru-calistirma
    python -m scripts.import_cami_listesi --il "İstanbul"
    python -m scripts.import_cami_listesi --ham-klasor veri/ham/cami_listesi/<klasör>
"""

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import ayarlari_getir
from app.core.veritabani import motoru_getir
from app.integrations import ham_depo
from app.integrations.cami_listesi.esleme import alan_eslemesini_yukle
from app.integrations.cami_listesi.istemci import CamiListesiBaglantiAyarlari, CamiListesiIstemcisi
from app.integrations.temel import DisKaynakHatasi
from app.services.ice_aktarma import KAYNAK, CamiListesiIceAktarmaServisi, IceAktarmaRaporu


def indir(il: str, ilce: str | None, sayfa_boyutu: int, bekleme_sn: float) -> Path:
    baglanti = CamiListesiBaglantiAyarlari.ayarlardan(ayarlari_getir())
    klasor = ham_depo.calisma_klasoru_olustur(KAYNAK, f"{il}_{ilce or ''}")
    okunan = 0
    toplam = 0
    sayfa_sayisi = 0
    with httpx.Client(timeout=60) as http:
        istemci = CamiListesiIstemcisi(
            baglanti, http, sayfa_boyutu=sayfa_boyutu, bekleme_sn=bekleme_sn
        )
        for sayfa in istemci.sayfalari_getir(il, ilce):
            ham_depo.sayfa_yaz(klasor, sayfa.offset, sayfa.ham)
            okunan += len(sayfa.kayitlar)
            toplam = sayfa.toplam
            sayfa_sayisi += 1
            print(f"  indirildi: {okunan}/{toplam}")
    ham_depo.ust_bilgi_yaz(
        klasor,
        {
            "kaynak": KAYNAK,
            "il": il,
            "ilce": ilce,
            "indirme_zamani": datetime.now(UTC).isoformat(),
            "sayfa_boyutu": sayfa_boyutu,
            "sayfa_sayisi": sayfa_sayisi,
            "toplam": toplam,
            "okunan_kayit": okunan,
        },
    )
    return klasor


def ham_kayitlari(klasor: Path) -> list[dict[str, Any]]:
    anahtar = alan_eslemesini_yukle()["yanit"]["kayitlar"]
    kayitlar: list[dict[str, Any]] = []
    for govde in ham_depo.sayfalari_oku(klasor):
        veri = govde.get(anahtar)
        if not isinstance(veri, list):
            raise DisKaynakHatasi(f"{klasor}: bir sayfada kayıt listesi yok.")
        kayitlar.extend(veri)
    return kayitlar


def raporu_yazdir(rapor: IceAktarmaRaporu, klasor: Path) -> None:
    baslik = "KURU ÇALIŞTIRMA (veritabanına yazılmadı)" if rapor.kuru_calistirma else "TAMAMLANDI"
    print(f"\n=== Cami listesi içe aktarma: {baslik} ===")
    print(f"İl / ilçe      : {rapor.il} / {rapor.ilce or 'tümü'}")
    print(f"Ham veri       : {klasor}")
    print(f"Çalışma kimliği: {rapor.calisma_id or '-'}")
    print(f"Okunan         : {rapor.okunan}")
    print(f"Eklenen        : {rapor.eklenen}")
    print(f"Güncellenen    : {rapor.guncellenen}")
    print(f"Değişmeyen     : {rapor.degismeyen}")
    print(f"Atlanan (çift) : {rapor.atlanan}")
    print(f"Hatalı         : {rapor.hatali}")
    print(f"Çakışan        : {rapor.cakisan}")
    print(f"Kaynakta kayıp : {rapor.kaybolan}")
    print(f"Tür dağılımı   : {dict(rapor.tur_dagilimi)}")
    if rapor.sorunlar:
        print("Sorunlar       :")
        for tur, adet in rapor.sorunlar.most_common():
            print(f"  - {tur}: {adet}")


def main() -> int:
    ayristirici = argparse.ArgumentParser(description="Cami listesini içe aktarır.")
    ayristirici.add_argument("--il", default="İstanbul")
    ayristirici.add_argument("--ilce", default=None, help="Yalnızca bir ilçe (deneme için)")
    ayristirici.add_argument(
        "--ham-klasor",
        type=Path,
        default=None,
        help="Daha önce indirilmiş ham veriyi işle (kaynağa istek atmaz)",
    )
    ayristirici.add_argument(
        "--kuru-calistirma", action="store_true", help="Her şeyi yap ama veritabanına yazma"
    )
    ayristirici.add_argument("--sayfa-boyutu", type=int, default=200)
    ayristirici.add_argument(
        "--bekleme", type=float, default=2.0, help="İstekler arası bekleme (saniye)"
    )
    arg = ayristirici.parse_args()

    try:
        if arg.ham_klasor is None:
            print(f"İndiriliyor: {arg.il} / {arg.ilce or 'tümü'}")
            klasor = indir(arg.il, arg.ilce, arg.sayfa_boyutu, arg.bekleme)
        else:
            klasor = arg.ham_klasor
        # İl ve ilçe, ham verinin kendi üst bilgisinden alınır (yanlış eşleşmeyi önler)
        ust = ham_depo.ust_bilgi_oku(klasor)
        il, ilce = str(ust["il"]), ust.get("ilce")
        kayitlar = ham_kayitlari(klasor)
        with Session(motoru_getir()) as oturum:
            rapor = CamiListesiIceAktarmaServisi(oturum).calistir(
                kayitlar,
                il=il,
                ilce=ilce,
                beklenen_toplam=int(ust["toplam"]),
                parametreler={"ham_klasor": klasor.name},
                kuru_calistirma=arg.kuru_calistirma,
            )
    except DisKaynakHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    raporu_yazdir(rapor, klasor)
    return 0


if __name__ == "__main__":
    sys.exit(main())
