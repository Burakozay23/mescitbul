"""Diyanet konumlarına OSM ibadet yeri noktalarından koordinat atayan servis.

Bu servis koordinatı yalnızca ADAY olarak yazar: `koordinat_durumu = dogrulanmadi`. Bu yüzden
hiçbir konum haritada görünmez. Hangi güven puanının yayınlanacağına kullanıcı karar verir;
yayınlama ayrı bir adımdır.

Tekrar çalıştırılabilir: önceki OSM eşleştirmeleri sıfırlanıp yeniden hesaplanır. Kullanıcı GPS'i,
yönetici girişi, yayınlanmış veya `geom` alanı kilitli konumlara dokunulmaz.
"""

import csv
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geoalchemy2 import WKTElement
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.temel import DisKaynakHatasi
from app.models import DisKaynakKaydi, Konum
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu
from app.repositories.osm_deposu import OsmDeposu
from app.services.eslestirme_kurallari import (
    DiyanetAdayi,
    Eslesme,
    OsmAdayi,
    eslestir,
)

YONTEM = "osm_eslesme"


@dataclass
class EslestirmeRaporu:
    il: str
    kuru_calistirma: bool
    aday_konum: int = 0
    aday_osm: int = 0
    eslesen: int = 0
    belirsiz: int = 0
    guven: Counter[int] = field(default_factory=Counter)
    ayni_mahalle: int = 0
    csv_eslesen: Path | None = None
    csv_eslesmeyen: Path | None = None

    def yazdir(self) -> None:
        baslik = "KURU ÇALIŞTIRMA (yazılmadı)" if self.kuru_calistirma else "TAMAMLANDI"
        oran = 100 * self.eslesen / self.aday_konum if self.aday_konum else 0.0
        print(f"\n=== Koordinat eşleştirme (OSM): {baslik} ===")
        print(f"İl                  : {self.il}")
        print(f"Eşleştirilebilir    : {self.aday_konum} konum, {self.aday_osm} OSM noktası")
        print(f"Eşleşen             : {self.eslesen} (%{oran:.1f})")
        print(f"  aynı mahallede    : {self.ayni_mahalle}")
        print(f"Belirsiz (atlanan)  : {self.belirsiz}")
        print("Güven dağılımı      :")
        for puan in sorted(self.guven, reverse=True):
            print(f"  {puan}: {self.guven[puan]}")
        if self.csv_eslesen:
            print(f"Kontrol listesi     : {self.csv_eslesen}")
        if self.csv_eslesmeyen:
            print(f"Eşleşmeyenler       : {self.csv_eslesmeyen}")
        print("Not: Koordinatlar 'dogrulanmadi' olarak yazıldı; haritada görünmezler.")


class KoordinatEslestirmeServisi:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum
        self._depo = IceAktarmaDeposu(oturum)
        self._osm = OsmDeposu(oturum)

    def calistir(
        self,
        *,
        il: str,
        rapor_klasoru: Path | None = None,
        kuru_calistirma: bool = False,
    ) -> EslestirmeRaporu:
        rapor = EslestirmeRaporu(il=il, kuru_calistirma=kuru_calistirma)
        try:
            il_id = self._depo.il_kimligi(il)
            if il_id is None:
                raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
            konum_satirlari = self._osm.eslestirilebilir_konumlar(il_id)
            osm_satirlari = self._osm.osm_adaylari(il_id)
            rapor.aday_konum, rapor.aday_osm = len(konum_satirlari), len(osm_satirlari)

            sonuc = eslestir(
                [
                    DiyanetAdayi(str(s.konum_id), s.ad, str(s.ilce_id), s.mahalle)
                    for s in konum_satirlari
                ],
                [
                    OsmAdayi(s.dis_kimlik, s.ad, s.ilce_id, s.mahalle, s.enlem, s.boylam)
                    for s in osm_satirlari
                ],
            )
            self._onceki_eslesmeleri_sifirla({s.konum_id for s in konum_satirlari}, il_id)
            self._yaz(sonuc.eslesmeler)

            rapor.eslesen = len(sonuc.eslesmeler)
            rapor.belirsiz = len(sonuc.belirsiz)
            rapor.guven = Counter(e.guven for e in sonuc.eslesmeler)
            rapor.ayni_mahalle = sum(e.ayni_mahalle for e in sonuc.eslesmeler)
            if rapor_klasoru is not None:
                self._csv_yaz(
                    rapor,
                    rapor_klasoru,
                    sonuc.eslesmeler,
                    konum_satirlari,
                    osm_satirlari,
                    set(sonuc.belirsiz),
                )
            self._oturum.flush()
        except Exception:
            self._oturum.rollback()
            raise
        if kuru_calistirma:
            self._oturum.rollback()
        else:
            self._oturum.commit()
        return rapor

    def _onceki_eslesmeleri_sifirla(self, konum_kimlikleri: set[uuid.UUID], il_id: int) -> None:
        for konum in self._oturum.scalars(
            select(Konum).where(Konum.id.in_(konum_kimlikleri), Konum.koordinat_yontemi == YONTEM)
        ):
            konum.geom = None
            konum.koordinat_durumu = "yok"
            konum.koordinat_yontemi = None
            konum.koordinat_guveni = None
        for kayit in self._oturum.scalars(
            select(DisKaynakKaydi).where(
                DisKaynakKaydi.kaynak == "osm", DisKaynakKaydi.konum_id.in_(konum_kimlikleri)
            )
        ):
            kayit.konum_id = None
            kayit.normalize_veri = {
                k: v for k, v in (kayit.normalize_veri or {}).items() if k != "eslesme"
            }
        self._oturum.flush()

    def _yaz(self, eslesmeler: list[Eslesme]) -> None:
        osm_kayitlari = {
            k.dis_kimlik: k
            for k in self._oturum.scalars(
                select(DisKaynakKaydi).where(
                    DisKaynakKaydi.kaynak == "osm",
                    DisKaynakKaydi.dis_kimlik.in_([e.osm.kimlik for e in eslesmeler]),
                )
            )
        }
        konumlar = {
            k.id: k
            for k in self._oturum.scalars(
                select(Konum).where(Konum.id.in_([uuid.UUID(e.diyanet.kimlik) for e in eslesmeler]))
            )
        }
        for e in eslesmeler:
            konum = konumlar[uuid.UUID(e.diyanet.kimlik)]
            konum.geom = WKTElement(f"POINT({e.osm.boylam} {e.osm.enlem})", srid=4326)
            konum.koordinat_durumu = "dogrulanmadi"
            konum.koordinat_yontemi = YONTEM
            konum.koordinat_guveni = e.guven
            kayit = osm_kayitlari[e.osm.kimlik]
            kayit.konum_id = konum.id
            kayit.normalize_veri = {
                **(kayit.normalize_veri or {}),
                "eslesme": {
                    "benzerlik": round(e.benzerlik, 3),
                    "ayni_mahalle": e.ayni_mahalle,
                    "tekil": e.tekil,
                    "guven": e.guven,
                    "zaman": datetime.now(UTC).isoformat(),
                },
            }

    @staticmethod
    def _csv_yaz(
        rapor: EslestirmeRaporu,
        klasor: Path,
        eslesmeler: list[Eslesme],
        konum_satirlari: list[Any],
        osm_satirlari: list[Any],
        belirsizler: set[str],
    ) -> None:
        klasor.mkdir(parents=True, exist_ok=True)
        zaman = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        konum_bilgisi = {str(s.konum_id): s for s in konum_satirlari}
        osm_adresi = {s.dis_kimlik: s.osm_adresi for s in osm_satirlari}

        rapor.csv_eslesen = klasor / f"koordinat_eslesen_{zaman}.csv"
        # utf-8-sig: Excel Türkçe karakterleri doğru açsın
        with rapor.csv_eslesen.open("w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow(
                [
                    "guven",
                    "benzerlik",
                    "ayni_mahalle",
                    "ilce",
                    "diyanet_ad",
                    "diyanet_mahalle",
                    "diyanet_adres",
                    "osm_ad",
                    "osm_mahalle",
                    "enlem",
                    "boylam",
                    "google_haritalar",
                    "osm",
                ]
            )
            for e in sorted(eslesmeler, key=lambda x: (-x.guven, x.diyanet.ad)):
                k = konum_bilgisi[e.diyanet.kimlik]
                yazici.writerow(
                    [
                        e.guven,
                        f"{e.benzerlik:.2f}",
                        "evet" if e.ayni_mahalle else "hayir",
                        k.ilce_adi,
                        e.diyanet.ad,
                        e.diyanet.mahalle or "",
                        k.adres or "",
                        e.osm.ad,
                        e.osm.mahalle or "",
                        f"{e.osm.enlem:.6f}",
                        f"{e.osm.boylam:.6f}",
                        f"https://www.google.com/maps?q={e.osm.enlem:.6f},{e.osm.boylam:.6f}",
                        osm_adresi.get(e.osm.kimlik, ""),
                    ]
                )

        eslesen_kimlikler = {e.diyanet.kimlik for e in eslesmeler}
        rapor.csv_eslesmeyen = klasor / f"koordinat_eslesmeyen_{zaman}.csv"
        with rapor.csv_eslesmeyen.open("w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow(["sebep", "ilce", "diyanet_ad", "diyanet_mahalle", "diyanet_adres"])
            for kimlik, k in sorted(konum_bilgisi.items(), key=lambda x: x[1].ad):
                if kimlik in eslesen_kimlikler:
                    continue
                sebep = "belirsiz" if kimlik in belirsizler else "aday_yok"
                yazici.writerow([sebep, k.ilce_adi, k.ad, k.mahalle or "", k.adres or ""])
