"""MetroMescit hat sayfalarına gömülü durak verisini çözer.

Site Next.js ile sunuluyor; her hat sayfasının HTML'inde `self.__next_f.push([1,"..."])`
parçaları içinde iki JSON alanı var. Alanlar 8 Aralık 2026'da gerçek sayfalarla doğrulandı:

- `stations`: hattaki duraklar (sıralı). Kullanılan alanlar: `id`, `name`, `slug`,
  `order_index`, `physical_station_id`, `floor_description`, `direction_notes`, `notes`,
  `is_underground`, `needs_turnstile_exit`.
- `physicalById`: fiziksel istasyon (birden çok hattın paylaştığı bina) → mescit bilgisi.
  `prayer_room_status` ("yes" | "no" | "unknown"; sitede yeşil = "yes"),
  `prayer_room_active` (false = mescit var ama açılmamış), `verification_source`
  ("verified" = yerinde doğrulandı, "hearsay" = kullanıcı bildirimi), `verified_at`,
  `has_wudu` (abdest imkânı; null = bilinmiyor), `wudu_location`, `prayer_not_recommended`.

Koordinat yok; koordinat OSM istasyon noktalarından bulunur.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any

from app.integrations.temel import DisKaynakHatasi

_PARCA_DESENI = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')
_HAT_BAGLANTISI = re.compile(r'href="/tr/hat/([a-z0-9]+)"')


def gomulu_metin(html: str) -> str:
    """Sayfadaki tüm gömülü veri parçalarını çözüp birleştirir."""
    parcalar = [json.loads(m.group(1)) for m in _PARCA_DESENI.finditer(html)]
    if not parcalar:
        raise DisKaynakHatasi(
            "Sayfada gömülü veri (self.__next_f) bulunamadı; site yapısı değişmiş"
        )
    return "".join(parcalar)


def alan_oku(metin: str, anahtar: str) -> Any:
    """Gömülü metinde `"anahtar":` ile başlayan JSON değerini okur."""
    isaret = f'"{anahtar}":'
    konum = metin.find(isaret)
    if konum < 0:
        raise DisKaynakHatasi(f"Gömülü veride '{anahtar}' alanı yok; site yapısı değişmiş")
    try:
        baslangic = konum + len(isaret)
        while metin[baslangic : baslangic + 1].isspace():
            baslangic += 1
        deger, _ = json.JSONDecoder().raw_decode(metin, baslangic)
    except ValueError as hata:
        raise DisKaynakHatasi(f"'{anahtar}' alanı JSON olarak okunamadı") from hata
    return deger


def hat_sluglari(ana_sayfa_html: str) -> list[str]:
    """Ana sayfadaki hat bağlantıları (sırası korunur, tekrarsız)."""
    sluglar = list(dict.fromkeys(_HAT_BAGLANTISI.findall(ana_sayfa_html)))
    if not sluglar:
        raise DisKaynakHatasi("Ana sayfada hat bağlantısı bulunamadı; site yapısı değişmiş")
    return sluglar


@dataclass
class FizikselIstasyon:
    kimlik: str
    ad: str
    mescit_durumu: str
    mescit_aktif: bool
    dogrulama_kaynagi: str | None
    dogrulama_zamani: str | None
    abdest: bool | None
    abdest_yeri: str | None
    namaz_onerilmez: bool
    hatlar: list[str] = field(default_factory=list)
    # Hat → o hattaki önceki/sonraki durağın adı (aynı adlı istasyonları ayırt etmek için)
    komsular: dict[str, list[str]] = field(default_factory=dict)
    # İlk görülen hattaki durak bilgisi (aynı fiziksel istasyonda hatlar arasında aynıdır)
    durak_slug: str | None = None
    kat: str | None = None
    tarif: str | None = None
    notlar: str | None = None
    yer_altinda: bool | None = None
    turnike_cikisi: bool | None = None

    @property
    def mescit_var(self) -> bool:
        """Sitede yeşil gösterilen durum: mescit var ve hizmette."""
        return self.mescit_durumu == "yes" and self.mescit_aktif

    def sozluk(self) -> dict[str, Any]:
        return {
            "kimlik": self.kimlik,
            "ad": self.ad,
            "mescit_durumu": self.mescit_durumu,
            "mescit_aktif": self.mescit_aktif,
            "dogrulama_kaynagi": self.dogrulama_kaynagi,
            "dogrulama_zamani": self.dogrulama_zamani,
            "abdest": self.abdest,
            "abdest_yeri": self.abdest_yeri,
            "namaz_onerilmez": self.namaz_onerilmez,
            "hatlar": list(self.hatlar),
            "komsular": {h: list(k) for h, k in self.komsular.items()},
            "durak_slug": self.durak_slug,
            "kat": self.kat,
            "tarif": self.tarif,
            "notlar": self.notlar,
            "yer_altinda": self.yer_altinda,
            "turnike_cikisi": self.turnike_cikisi,
        }


def _metin(deger: Any) -> str | None:
    if not isinstance(deger, str):
        return None
    temiz = deger.strip()
    return temiz or None


def _mantiksal(deger: Any) -> bool | None:
    return deger if isinstance(deger, bool) else None


def fiziksel_istasyonlar(hat_sayfalari: dict[str, str]) -> list[FizikselIstasyon]:
    """Hat slug'ı → hat sayfası HTML'i. Fiziksel istasyonları tekrarsız döndürür."""
    sonuc: dict[str, FizikselIstasyon] = {}
    for slug, html in hat_sayfalari.items():
        metin = gomulu_metin(html)
        duraklar = alan_oku(metin, "stations")
        fizikseller = alan_oku(metin, "physicalById")
        if not isinstance(duraklar, list) or not isinstance(fizikseller, dict):
            raise DisKaynakHatasi(f"{slug}: 'stations' liste, 'physicalById' sözlük olmalı")
        sirali = sorted(duraklar, key=lambda d: d.get("order_index", 0))
        adlar = [str(d.get("name") or "").strip() for d in sirali]
        for sira, durak in enumerate(sirali):
            kimlik = durak.get("physical_station_id")
            fiziksel = fizikseller.get(kimlik) if isinstance(kimlik, str) else None
            if fiziksel is None:
                raise DisKaynakHatasi(f"{slug}: '{durak.get('name')}' fiziksel istasyonu yok")
            istasyon = sonuc.get(kimlik)
            if istasyon is None:
                istasyon = FizikselIstasyon(
                    kimlik=kimlik,
                    ad=str(fiziksel.get("name") or durak.get("name") or "").strip(),
                    mescit_durumu=str(fiziksel.get("prayer_room_status") or "unknown"),
                    mescit_aktif=fiziksel.get("prayer_room_active") is not False,
                    dogrulama_kaynagi=_metin(fiziksel.get("verification_source")),
                    dogrulama_zamani=_metin(fiziksel.get("verified_at")),
                    abdest=_mantiksal(fiziksel.get("has_wudu")),
                    abdest_yeri=_metin(fiziksel.get("wudu_location")),
                    namaz_onerilmez=fiziksel.get("prayer_not_recommended") is True,
                )
                sonuc[kimlik] = istasyon
            if slug not in istasyon.hatlar:
                istasyon.hatlar.append(slug)
            istasyon.komsular[slug] = [
                adlar[j] for j in (sira - 1, sira + 1) if 0 <= j < len(adlar) and adlar[j]
            ]
            _eksikleri_doldur(istasyon, durak)
    return list(sonuc.values())


def _eksikleri_doldur(istasyon: FizikselIstasyon, durak: dict[str, Any]) -> None:
    """Durak metinleri bazen yalnızca bir hattın kaydında dolu; ilk dolu değer alınır."""
    gelen = {
        "durak_slug": _metin(durak.get("slug")),
        "kat": _metin(durak.get("floor_description")),
        "tarif": _metin(durak.get("direction_notes")),
        "notlar": _metin(durak.get("notes")),
        "yer_altinda": _mantiksal(durak.get("is_underground")),
        "turnike_cikisi": _mantiksal(durak.get("needs_turnstile_exit")),
    }
    for alan, deger in gelen.items():
        if getattr(istasyon, alan) is None and deger is not None:
            setattr(istasyon, alan, deger)
