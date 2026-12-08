"""MetroMescit istasyonunu OSM istasyon noktasıyla eşleştirme kuralları (saf fonksiyonlar).

Kurallar:
- Ad: normalleştirilmiş adlar aynıysa "tam" (güven 85). Değilse "kısmi" (güven 75): bir adın
  tire ile ayrılmış parçası ötekine eşit ("Kirazlı-Bağcılar" ↔ "Kirazlı") ya da biri ötekinin
  kelime sınırında başı ("Sabiha Gökçen" ↔ "Sabiha Gökçen Havalimanı").
- Tür: Marmaray hattı yalnızca tren istasyonuyla, metro hatları yalnızca metro istasyonuyla
  eşleşir (Pendik Marmaray ile Pendik M4 ayrı yerlerdir).
- Birden çok hatlı istasyonda her hattan bir aday birbirine yakın olmalı; aynı adlı uzak
  istasyonlar (Göztepe M4 ↔ M7) hattaki komşu duraklara uzaklıkla ayrılır; ayrılamazsa karar yok.
"""

import math
from dataclasses import dataclass
from typing import Any

from app.core.metin import tr_normalize

GUVEN_TAM = 85
GUVEN_KISMI = 75
YAYILIM_ESIGI_M = 600.0
MARMARAY_HATTI = "mr"


@dataclass(frozen=True)
class OsmIstasyonu:
    kimlik: str  # "node/123"
    ad: str
    enlem: float
    boylam: float
    turler: frozenset[str]  # {"metro", "marmaray"}; boşsa tür bilinmiyor


@dataclass(frozen=True)
class IstasyonKarari:
    osm: OsmIstasyonu
    guven: int
    eslesme: str  # "tam" | "kismi"
    aday_sayisi: int
    yayilim_m: float


def mesafe_m(enlem1: float, boylam1: float, enlem2: float, boylam2: float) -> float:
    """İki nokta arası yaklaşık mesafe (haversine, metre)."""
    r = 6_371_000.0
    f1, f2 = math.radians(enlem1), math.radians(enlem2)
    df = f2 - f1
    dl = math.radians(boylam2 - boylam1)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def osm_turleri(etiketler: dict[str, str]) -> frozenset[str] | None:
    """İstasyonun türleri. Füniküler gibi kapsam dışı istasyonlar için None."""
    istasyon = etiketler.get("station")
    if istasyon == "funicular":
        return None
    ag = tr_normalize(etiketler.get("network", ""))
    turler: set[str] = set()
    if (
        istasyon in ("subway", "light_rail")
        or etiketler.get("subway") == "yes"
        or etiketler.get("light_rail") == "yes"
        or "metro" in ag
        or (len(ag) <= 4 and ag.startswith("m") and ag[1:2].isdigit())
    ):
        turler.add("metro")
    if etiketler.get("train") == "yes" or istasyon == "train" or "marmaray" in ag:
        turler.add("marmaray")
    return frozenset(turler)


def osm_istasyonu(oge: dict[str, Any]) -> OsmIstasyonu | None:
    etiketler = oge.get("tags") or {}
    ad = etiketler.get("name")
    turler = osm_turleri(etiketler)
    if not ad or turler is None:
        return None
    if "lat" in oge and "lon" in oge:
        enlem, boylam = float(oge["lat"]), float(oge["lon"])
    elif isinstance(oge.get("center"), dict):
        enlem, boylam = float(oge["center"]["lat"]), float(oge["center"]["lon"])
    else:
        return None
    return OsmIstasyonu(f"{oge['type']}/{oge['id']}", ad, enlem, boylam, turler)


def hat_turu(hat: str) -> str:
    return "marmaray" if hat == MARMARAY_HATTI else "metro"


def _ad(metin: str) -> str:
    return " ".join(tr_normalize(metin).replace("-", " - ").split())


def _parcalar(ad: str) -> set[str]:
    return {p.strip() for p in ad.split(" - ") if p.strip()}


def ad_eslesmesi(istasyon_adi: str, osm_adi: str) -> str | None:
    a, b = _ad(istasyon_adi), _ad(osm_adi)
    if a == b or _parcalar(a) == _parcalar(b):
        return "tam"
    if _parcalar(a) & _parcalar(b):
        return "kismi"
    kisa, uzun = sorted((a, b), key=len)
    if uzun.startswith(kisa + " "):
        return "kismi"
    return None


def hat_adaylari(ad: str, hat: str, adaylar: list[OsmIstasyonu]) -> tuple[list[OsmIstasyonu], str]:
    """Bir hattaki durak için türü uyan, adı eşleşen noktalar (önce tam, yoksa kısmi)."""
    tur = hat_turu(hat)
    gruplar: dict[str, list[OsmIstasyonu]] = {"tam": [], "kismi": []}
    for aday in adaylar:
        if aday.turler and tur not in aday.turler:
            continue
        eslesme = ad_eslesmesi(ad, aday.ad)
        if eslesme is not None:
            gruplar[eslesme].append(aday)
    return (gruplar["tam"], "tam") if gruplar["tam"] else (gruplar["kismi"], "kismi")


def _yakin(a: OsmIstasyonu, b: OsmIstasyonu) -> float:
    return mesafe_m(a.enlem, a.boylam, b.enlem, b.boylam)


def _yayilim(noktalar: list[OsmIstasyonu]) -> float:
    return max((_yakin(x, y) for x in noktalar for y in noktalar), default=0.0)


def istasyon_karari(
    istasyon_adi: str,
    hatlar: list[str],
    adaylar: list[OsmIstasyonu],
    komsular: dict[str, list[str]] | None = None,
) -> IstasyonKarari | str:
    """Karar ya da kararsızlık sebebi ("osm_bulunamadi" | "belirsiz").

    1. Her hat için ayrı aday listesi çıkarılır (tür + ad).
    2. Tutarlı nokta: aday bulunan her hattan YAYILIM_ESIGI_M içinde bir aday olan nokta.
    3. Tutarlı noktalar birbirinden uzaksa (aynı adlı başka istasyon), hattaki komşu duraklara
       ortalama uzaklığı en az olan seçilir; ikinci en iyi en az iki kat uzak olmalıdır.
    """
    hat_listesi = hatlar or ["metro"]
    hat_gruplari: dict[str, list[OsmIstasyonu]] = {}
    eslesmeler: dict[str, str] = {}
    for hat in hat_listesi:
        grup, eslesme = hat_adaylari(istasyon_adi, hat, adaylar)
        if grup:
            hat_gruplari[hat] = grup
            for aday in grup:
                eslesmeler.setdefault(aday.kimlik, eslesme)
    if not hat_gruplari:
        return "osm_bulunamadi"

    birlesik = list({a.kimlik: a for g in hat_gruplari.values() for a in g}.values())
    tutarli = [
        a
        for a in birlesik
        if all(any(_yakin(a, b) <= YAYILIM_ESIGI_M for b in g) for g in hat_gruplari.values())
    ]
    if not tutarli:
        return "belirsiz"
    if _yayilim(tutarli) > YAYILIM_ESIGI_M:
        secili = _komsuya_gore(tutarli, hat_gruplari, adaylar, komsular or {})
        if secili is None:
            return "belirsiz"
        tutarli = [a for a in tutarli if _yakin(a, secili) <= YAYILIM_ESIGI_M]

    ilk_tur = hat_turu(hat_listesi[0])
    secilen = min(tutarli, key=lambda a: (ilk_tur not in a.turler, not a.turler, a.kimlik))
    eslesme = eslesmeler[secilen.kimlik]
    return IstasyonKarari(
        osm=secilen,
        guven=GUVEN_TAM if eslesme == "tam" else GUVEN_KISMI,
        eslesme=eslesme,
        aday_sayisi=len(birlesik),
        yayilim_m=round(_yayilim(tutarli), 1),
    )


def _komsuya_gore(
    noktalar: list[OsmIstasyonu],
    hat_gruplari: dict[str, list[OsmIstasyonu]],
    adaylar: list[OsmIstasyonu],
    komsular: dict[str, list[str]],
) -> OsmIstasyonu | None:
    komsu_noktalari: list[list[OsmIstasyonu]] = []
    for hat in hat_gruplari:
        for komsu in komsular.get(hat, []):
            grup, _ = hat_adaylari(komsu, hat, adaylar)
            if grup:
                komsu_noktalari.append(grup)
    if not komsu_noktalari:
        return None

    def puan(nokta: OsmIstasyonu) -> float:
        uzakliklar = [min(_yakin(nokta, k) for k in grup) for grup in komsu_noktalari]
        return sum(uzakliklar) / len(uzakliklar)

    sirali = sorted(noktalar, key=puan)
    en_iyi = sirali[0]
    rakipler = [n for n in sirali[1:] if _yakin(n, en_iyi) > YAYILIM_ESIGI_M]
    if rakipler and puan(rakipler[0]) < 2 * puan(en_iyi):
        return None
    return en_iyi
