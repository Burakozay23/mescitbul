"""OSM idari sınırlarını ve ibadet yerlerini veritabanına yükleyen servis.

- İlçe sınırları (admin_level=6) → `ilceler.sinir` (ada göre eşleşir).
- Mahalle sınırları (admin_level=8) → `mahalleler` (ilçesi geometriden bulunur).
- İbadet yerleri → `dis_kaynak_kayitlari` (kaynak = osm). Konuma bağlama işini eşleştirme
  servisi yapar; bu servis yalnızca ham noktaları ve bulundukları ilçe/mahalleyi kaydeder.

Tekrar çalıştırılabilir: aynı OSM öğesi aynı kayda yazılır, çift kayıt oluşmaz.
"""

import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.metin import tr_normalize
from app.integrations.cami_listesi.normalize import icerik_ozeti
from app.integrations.temel import DisKaynakHatasi
from app.models import DisKaynakKaydi
from app.repositories.ice_aktarma_deposu import IceAktarmaDeposu
from app.repositories.osm_deposu import OsmDeposu

KAYNAK = "osm"


@dataclass
class OsmYuklemeRaporu:
    il: str
    kuru_calistirma: bool
    calisma_id: uuid.UUID | None = None
    ilce_siniri: Counter[str] = field(default_factory=Counter)
    mahalle: Counter[str] = field(default_factory=Counter)
    ibadet_yeri: Counter[str] = field(default_factory=Counter)

    def yazdir(self) -> None:
        baslik = "KURU ÇALIŞTIRMA (yazılmadı)" if self.kuru_calistirma else "TAMAMLANDI"
        print(f"\n=== OSM yükleme: {baslik} ===")
        print(f"İl              : {self.il}")
        print(f"Çalışma kimliği : {self.calisma_id or '-'}")
        print(f"İlçe sınırları  : {dict(self.ilce_siniri)}")
        print(f"Mahalleler      : {dict(self.mahalle)}")
        print(f"İbadet yerleri  : {dict(self.ibadet_yeri)}")


def wkt_cizgileri(iliski: dict[str, Any]) -> str | None:
    """İlişkinin yol üyelerinden MULTILINESTRING WKT'si üretir (boylam enlem sırasıyla)."""
    parcalar: list[str] = []
    for uye in iliski.get("members", []):
        if uye.get("type") != "way" or not uye.get("geometry"):
            continue
        noktalar = ", ".join(f"{n['lon']} {n['lat']}" for n in uye["geometry"])
        parcalar.append(f"({noktalar})")
    return f"MULTILINESTRING({', '.join(parcalar)})" if parcalar else None


def nokta_koordinati(oge: dict[str, Any]) -> tuple[float, float] | None:
    """Düğüm için kendi koordinatı, yol/ilişki için `out center` merkez noktası."""
    if "lat" in oge and "lon" in oge:
        return float(oge["lat"]), float(oge["lon"])
    merkez = oge.get("center")
    if isinstance(merkez, dict) and "lat" in merkez and "lon" in merkez:
        return float(merkez["lat"]), float(merkez["lon"])
    return None


def cemevi_mi(etiketler: dict[str, str]) -> bool:
    ad = tr_normalize(etiketler.get("name", ""))
    return ad.endswith("cemevi") or etiketler.get("denomination") == "alevi"


class OsmYuklemeServisi:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum
        self._depo = IceAktarmaDeposu(oturum)
        self._osm = OsmDeposu(oturum)

    def calistir(
        self,
        *,
        il: str,
        sinirlar: dict[str, Any],
        ibadet_yerleri: dict[str, Any],
        parametreler: dict[str, Any] | None = None,
        kuru_calistirma: bool = False,
    ) -> OsmYuklemeRaporu:
        rapor = OsmYuklemeRaporu(il=il, kuru_calistirma=kuru_calistirma)
        try:
            il_id = self._depo.il_kimligi(il)
            if il_id is None:
                raise DisKaynakHatasi(f"İl veritabanında bulunamadı: {il}")
            calisma = self._depo.calisma_olustur(
                KAYNAK, {"il": il, "kuru_calistirma": kuru_calistirma, **(parametreler or {})}
            )
            rapor.calisma_id = calisma.id
            self._sinirlari_yukle(rapor, il_id, sinirlar.get("elements", []))
            self._ibadet_yerlerini_yukle(
                rapor, il_id, ibadet_yerleri.get("elements", []), calisma.id
            )
            calisma.eklenen = rapor.ibadet_yeri["eklenen"]
            calisma.guncellenen = rapor.ibadet_yeri["guncellenen"]
            calisma.degismeyen = rapor.ibadet_yeri["degismeyen"]
            calisma.durum = "tamamlandi"
            calisma.bitis = datetime.now(UTC)
            self._oturum.flush()
        except Exception:
            self._oturum.rollback()
            raise
        if kuru_calistirma:
            self._oturum.rollback()
            rapor.calisma_id = None
        else:
            self._oturum.commit()
        return rapor

    def _sinirlari_yukle(
        self, rapor: OsmYuklemeRaporu, il_id: int, ogeler: list[dict[str, Any]]
    ) -> None:
        ilceler = self._depo.ilce_haritasi(il_id)
        # Önce ilçeler: mahallelerin ilçesi ilçe sınırlarından bulunur
        for oge in (o for o in ogeler if o.get("tags", {}).get("admin_level") == "6"):
            ilce_id = ilceler.get(tr_normalize(oge["tags"].get("name", "")))
            wkt = wkt_cizgileri(oge)
            if ilce_id is None:
                rapor.ilce_siniri["ilce_eslesmedi"] += 1
            elif wkt is None or not self._osm.ilce_sinirini_yaz(ilce_id, wkt):
                rapor.ilce_siniri["geometri_kurulamadi"] += 1
            else:
                rapor.ilce_siniri["yazildi"] += 1
        self._oturum.flush()
        for oge in (o for o in ogeler if o.get("tags", {}).get("admin_level") == "8"):
            wkt = wkt_cizgileri(oge)
            ad = oge["tags"].get("name")
            if not ad:
                rapor.mahalle["adsiz"] += 1
                continue
            if wkt is None:
                rapor.mahalle["geometri_kurulamadi"] += 1
                continue
            rapor.mahalle[self._osm.mahalle_yaz(il_id, ad, int(oge["id"]), wkt)] += 1
        self._oturum.flush()

    def _ibadet_yerlerini_yukle(
        self,
        rapor: OsmYuklemeRaporu,
        il_id: int,
        ogeler: list[dict[str, Any]],
        calisma_id: uuid.UUID,
    ) -> None:
        mevcutlar = self._depo.dis_kayitlari(KAYNAK)
        gorulenler: set[str] = set()
        simdi = datetime.now(UTC)
        for oge in ogeler:
            dis_kimlik = f"{oge.get('type')}/{oge.get('id')}"
            koordinat = nokta_koordinati(oge)
            if koordinat is None:
                rapor.ibadet_yeri["koordinatsiz"] += 1
                self._depo.sorun_ekle(calisma_id, "koordinat_yok", {"oge": dis_kimlik}, dis_kimlik)
                continue
            gorulenler.add(dis_kimlik)
            etiketler: dict[str, str] = oge.get("tags", {})
            enlem, boylam = koordinat
            yer = self._osm.nokta_konumu(il_id, enlem, boylam)
            normalize = {
                "il_id": il_id,
                "ad": etiketler.get("name"),
                "enlem": enlem,
                "boylam": boylam,
                "ilce_id": str(yer.ilce_id) if yer.ilce_id else None,
                "mahalle_id": str(yer.mahalle_id) if yer.mahalle_id else None,
                "mahalle_adi": yer.mahalle_adi,
                "cemevi": cemevi_mi(etiketler),
                "osm_adresi": f"https://www.openstreetmap.org/{dis_kimlik}",
            }
            if not normalize["ad"]:
                rapor.ibadet_yeri["adsiz"] += 1
            if normalize["cemevi"]:
                rapor.ibadet_yeri["cemevi"] += 1
            if yer.ilce_id is None:
                rapor.ibadet_yeri["ilce_disinda"] += 1
            ozet = icerik_ozeti(oge)
            kayit = mevcutlar.get(dis_kimlik)
            if kayit is None:
                self._depo.ekle(
                    DisKaynakKaydi(
                        kaynak=KAYNAK,
                        dis_kimlik=dis_kimlik,
                        ham_veri=oge,
                        normalize_veri=normalize,
                        icerik_ozeti=ozet,
                        ilk_gorulme=simdi,
                        son_gorulme=simdi,
                        son_calisma_id=calisma_id,
                    )
                )
                rapor.ibadet_yeri["eklenen"] += 1
            else:
                durum = "degismeyen" if kayit.icerik_ozeti == ozet else "guncellenen"
                kayit.ham_veri = oge
                kayit.icerik_ozeti = ozet
                # İlçe/mahalle sınırlar değişmiş olabileceği için her seferinde yeniden yazılır;
                # eşleştirme sonucu (varsa) korunur
                eslesme = (kayit.normalize_veri or {}).get("eslesme")
                kayit.normalize_veri = {**normalize, **({"eslesme": eslesme} if eslesme else {})}
                kayit.son_gorulme = simdi
                kayit.kaynakta_var_mi = True
                kayit.son_calisma_id = calisma_id
                rapor.ibadet_yeri[durum] += 1
        for dis_kimlik, kayit in mevcutlar.items():
            ayni_il = (kayit.normalize_veri or {}).get("il_id") == il_id
            if ayni_il and dis_kimlik not in gorulenler and kayit.kaynakta_var_mi:
                kayit.kaynakta_var_mi = False
                kayit.son_calisma_id = calisma_id
                rapor.ibadet_yeri["kaynakta_kayboldu"] += 1
                self._depo.sorun_ekle(calisma_id, "kaynakta_kayboldu", {}, dis_kimlik)
        self._oturum.flush()
