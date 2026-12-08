"""İstasyon listesi sayfalarına gömülü durak verisini çözer.

Her hat sayfasında iki bölüm vardır: hattaki duraklar (sıralı) ve fiziksel istasyonlar
(birden çok hattın paylaştığı bina; mescit bilgisi burada). Sayfa yapısı ve alan adları
kaynağa özgüdür ve yerel eşleme dosyasından gelir (`esleme.py`).

Koordinat yok; koordinat OSM istasyon noktalarından bulunur.
"""

import json
from dataclasses import dataclass, field
from typing import Any

from app.integrations.istasyon_listesi.esleme import IstasyonEslemesi
from app.integrations.temel import DisKaynakHatasi


def gomulu_metin(html: str, esleme: IstasyonEslemesi) -> str:
    """Sayfadaki tüm gömülü veri parçalarını çözüp birleştirir."""
    parcalar = [json.loads(m.group(1)) for m in esleme.gomulu_parca.finditer(html)]
    if not parcalar:
        raise DisKaynakHatasi("Sayfada gömülü veri bulunamadı; sayfa yapısı değişmiş")
    return "".join(parcalar)


def alan_oku(metin: str, anahtar: str) -> Any:
    """Gömülü metinde `"anahtar":` ile başlayan JSON değerini okur."""
    isaret = f'"{anahtar}":'
    konum = metin.find(isaret)
    if konum < 0:
        raise DisKaynakHatasi(f"Gömülü veride '{anahtar}' alanı yok; sayfa yapısı değişmiş")
    try:
        baslangic = konum + len(isaret)
        while metin[baslangic : baslangic + 1].isspace():
            baslangic += 1
        deger, _ = json.JSONDecoder().raw_decode(metin, baslangic)
    except ValueError as hata:
        raise DisKaynakHatasi(f"'{anahtar}' alanı JSON olarak okunamadı") from hata
    return deger


def hat_kodlari(ana_sayfa_html: str, esleme: IstasyonEslemesi) -> list[str]:
    """Ana sayfadaki hat bağlantıları (sırası korunur, tekrarsız)."""
    kodlar = list(dict.fromkeys(esleme.hat_baglantisi.findall(ana_sayfa_html)))
    if not kodlar:
        raise DisKaynakHatasi("Ana sayfada hat bağlantısı bulunamadı; sayfa yapısı değişmiş")
    return kodlar


@dataclass
class FizikselIstasyon:
    kimlik: str
    ad: str
    mescit_durumu: str  # "var" | "yok" | "bilinmiyor"
    mescit_aktif: bool
    dogrulama_kaynagi: str | None  # "yerinde" | "bildirim"
    dogrulama_zamani: str | None
    abdest: bool | None
    abdest_yeri: str | None
    namaz_onerilmez: bool
    hatlar: list[str] = field(default_factory=list)
    # Hat → o hattaki önceki/sonraki durağın adı (aynı adlı istasyonları ayırt etmek için)
    komsular: dict[str, list[str]] = field(default_factory=dict)
    # Durak metinleri: hangi hattın kaydında doluysa oradan alınır
    durak_slug: str | None = None
    kat: str | None = None
    tarif: str | None = None
    notlar: str | None = None
    yer_altinda: bool | None = None
    turnike_cikisi: bool | None = None

    @property
    def mescit_var(self) -> bool:
        """Mescit var ve hizmette."""
        return self.mescit_durumu == "var" and self.mescit_aktif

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


def fiziksel_istasyonlar(
    hat_sayfalari: dict[str, str], esleme: IstasyonEslemesi
) -> list[FizikselIstasyon]:
    """Hat kodu → hat sayfası HTML'i. Fiziksel istasyonları tekrarsız döndürür."""
    d, f = esleme.durak, esleme.fiziksel
    sonuc: dict[str, FizikselIstasyon] = {}
    for hat, html in hat_sayfalari.items():
        metin = gomulu_metin(html, esleme)
        duraklar = alan_oku(metin, esleme.duraklar)
        fizikseller = alan_oku(metin, esleme.fizikseller)
        if not isinstance(duraklar, list) or not isinstance(fizikseller, dict):
            raise DisKaynakHatasi(f"{hat}: durak listesi veya fiziksel istasyon sözlüğü yok")
        sirali = sorted(duraklar, key=lambda x: x.get(d["sira"], 0))
        adlar = [str(x.get(d["ad"]) or "").strip() for x in sirali]
        for sira, durak in enumerate(sirali):
            kimlik = durak.get(d["fiziksel"])
            fiziksel = fizikseller.get(kimlik) if isinstance(kimlik, str) else None
            if fiziksel is None:
                raise DisKaynakHatasi(f"{hat}: '{durak.get(d['ad'])}' fiziksel istasyonu yok")
            istasyon = sonuc.get(kimlik)
            if istasyon is None:
                ham_durum = str(fiziksel.get(f["durum"]))
                ham_dogrulama = _metin(fiziksel.get(f["dogrulama_kaynagi"]))
                istasyon = FizikselIstasyon(
                    kimlik=kimlik,
                    ad=str(fiziksel.get(f["ad"]) or durak.get(d["ad"]) or "").strip(),
                    mescit_durumu=esleme.durum_degerleri.get(ham_durum, "bilinmiyor"),
                    mescit_aktif=fiziksel.get(f["aktif"]) is not False,
                    dogrulama_kaynagi=(
                        esleme.dogrulama_degerleri.get(ham_dogrulama, "diger")
                        if ham_dogrulama
                        else None
                    ),
                    dogrulama_zamani=_metin(fiziksel.get(f["dogrulama_zamani"])),
                    abdest=_mantiksal(fiziksel.get(f["abdest"])),
                    abdest_yeri=_metin(fiziksel.get(f["abdest_yeri"])),
                    namaz_onerilmez=fiziksel.get(f["onerilmez"]) is True,
                )
                sonuc[kimlik] = istasyon
            if hat not in istasyon.hatlar:
                istasyon.hatlar.append(hat)
            istasyon.komsular[hat] = [
                adlar[j] for j in (sira - 1, sira + 1) if 0 <= j < len(adlar) and adlar[j]
            ]
            _eksikleri_doldur(istasyon, durak, d)
    return list(sonuc.values())


def _eksikleri_doldur(istasyon: FizikselIstasyon, durak: dict[str, Any], d: dict[str, str]) -> None:
    """Durak metinleri bazen yalnızca bir hattın kaydında dolu; ilk dolu değer alınır."""
    gelen = {
        "durak_slug": _metin(durak.get(d["slug"])),
        "kat": _metin(durak.get(d["kat"])),
        "tarif": _metin(durak.get(d["tarif"])),
        "notlar": _metin(durak.get(d["notlar"])),
        "yer_altinda": _mantiksal(durak.get(d["yer_altinda"])),
        "turnike_cikisi": _mantiksal(durak.get(d["turnike_cikisi"])),
    }
    for alan, deger in gelen.items():
        if getattr(istasyon, alan) is None and deger is not None:
            setattr(istasyon, alan, deger)
