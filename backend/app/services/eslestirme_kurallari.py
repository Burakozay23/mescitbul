"""Diyanet kaydı ↔ OSM ibadet yeri eşleştirme kuralları (veritabanından bağımsız).

Yaklaşım (kullanıcıyla kararlaştırıldı, 7 Aralık 2026): "Adresteki mahallede, adı benzeyen bir
cami var mı?" Aynı ilçe zorunlu; aynı mahalle güçlü kanıt; ad benzerliği trigram ile ölçülür.
Emin olunamayan durumda (eşit güçte iki aday) eşleştirme YAPILMAZ.
"""

import re
from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise

from app.core.metin import tr_normalize

# tr_normalize'den sonraki hâlleriyle ("Câmii" → "camii")
_TUR_KELIMELERI = frozenset({"camii", "cami", "camisi", "mescidi", "mescit", "mescid"})
# "mahalesi": OSM'de görülen yazım hatası; "mahalle": "Yeni Mahalle" ↔ "Yeni Mahallesi"
_MAHALLE_KELIMELERI = frozenset({"mahallesi", "mahalle", "mahalesi", "mah", "mh"})
_NOKTALAMA = re.compile(r"[.,;:'’\"()\[\]/\\\-]+")
_PARANTEZ_ICI = re.compile(r"\([^)]*\)")

ADAY_ESIGI = 0.6  # bunun altındaki benzerlik aday bile sayılmaz
GUCLU_BENZERLIK = 0.8
TAM_BENZERLIK = 0.95


def _kelimeler(ad: str) -> list[str]:
    kelimeler = _NOKTALAMA.sub(" ", tr_normalize(ad)).split()
    return ["hazreti" if k == "hz" else k for k in kelimeler]


def cekirdek_adlar(ad: str) -> list[str]:
    """Karşılaştırılacak çekirdek ad varyantları.

    'Örnek Mahallesi Deneme Camii' → ['ornek deneme', 'deneme']
    Tür kelimeleri (camii, mescidi...) ve 'mahallesi' atılır; ayrıca mahalle önekinden
    sonrası ayrı bir varyant olarak denenir.
    """
    kelimeler = [k for k in _kelimeler(ad) if k not in _TUR_KELIMELERI]
    varyantlar: list[str] = []
    tam = [k for k in kelimeler if k not in _MAHALLE_KELIMELERI]
    if tam:
        varyantlar.append(" ".join(tam))
    son_mahalle = max(
        (i for i, k in enumerate(kelimeler) if k in _MAHALLE_KELIMELERI), default=None
    )
    if son_mahalle is not None:
        sonrasi = kelimeler[son_mahalle + 1 :]
        if sonrasi and " ".join(sonrasi) not in varyantlar:
            varyantlar.append(" ".join(sonrasi))
    return varyantlar


def mahalle_anahtari(ad: str | None) -> str | None:
    """'Zeyrek (merkez) Mahallesi' ve 'Zeyrek Mahallesi' → 'zeyrek'."""
    if not ad:
        return None
    kelimeler = [k for k in _kelimeler(_PARANTEZ_ICI.sub(" ", ad)) if k not in _MAHALLE_KELIMELERI]
    return " ".join(kelimeler) or None


def mahalle_uyumlu(a: str | None, b: str | None) -> bool:
    """Aynı mahalle mi? Biri diğerinin kelimelerini tümüyle içeriyorsa da evet.

    'cavusbasi ciftlik' ↔ 'ciftlik', 'sariyer merkez' ↔ 'merkez'.
    """
    ka, kb = mahalle_anahtari(a), mahalle_anahtari(b)
    if not ka or not kb:
        return False
    sa, sb = set(ka.split()), set(kb.split())
    return sa <= sb or sb <= sa


def _trigramlar(metin: str) -> set[str]:
    """PostgreSQL pg_trgm ile aynı mantık: her kelime '  k ' biçiminde doldurulur."""
    sonuc: set[str] = set()
    for kelime in metin.split():
        dolgulu = f"  {kelime} "
        sonuc.update(dolgulu[i : i + 3] for i in range(len(dolgulu) - 2))
    return sonuc


def benzerlik(a: str, b: str) -> float:
    ta, tb = _trigramlar(a), _trigramlar(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def ad_benzerligi(ad1: str, ad2: str) -> float:
    """İki adın çekirdek varyantları arasındaki en yüksek benzerlik (0–1).

    Boşluksuz hâller de karşılaştırılır: 'samli bahce' ↔ 'samlibahce'.
    """
    v1, v2 = cekirdek_adlar(ad1), cekirdek_adlar(ad2)
    return max(
        (
            max(benzerlik(a, b), benzerlik(a.replace(" ", ""), b.replace(" ", "")))
            for a in v1
            for b in v2
        ),
        default=0.0,
    )


# Kapsama ölçüsünde ayırt edici sayılmayan kelimeler
_ONVAN_KELIMELERI = frozenset({"hazreti", "mosque"})
_GENEL_KELIMELER = frozenset({"yeni", "eski", "merkez", "ulu", "buyuk", "kucuk", "carsi", "cami"})


def _kapsama_kelimeleri(ad: str) -> list[str]:
    """Addaki mahalle öneki atılır: 'Örnek Mahallesi Deneme Camii' → ['deneme']."""
    kelimeler = _kelimeler(_PARANTEZ_ICI.sub(" ", ad))
    son_mahalle = max((i for i, k in enumerate(kelimeler) if k in _MAHALLE_KELIMELERI), default=-1)
    return [k for k in kelimeler[son_mahalle + 1 :] if k not in _TUR_KELIMELERI | _ONVAN_KELIMELERI]


def yer_kelimeleri(*adlar: str | None) -> frozenset[str]:
    """Mahalle/ilçe adlarının kelimeleri: 'Güzelyalı Mahallesi' → {'guzelyali'}."""
    return frozenset(
        k for ad in adlar if ad for k in _kelimeler(ad) if k not in _MAHALLE_KELIMELERI
    )


# Yumuşama/sertleşme yazım farkları: 'alaaddin' ↔ 'alaattin', 'mehmed' ↔ 'mehmet'
_SES_KATLAMA = str.maketrans({"d": "t", "b": "p"})


def _kelime_uyar(a: str, b: str) -> bool:
    """Aynı kelime mi? 'alaaddin' ↔ 'alaattin' (yazım farkı), 'mustafa' ↔ 'mustafapasa'
    (bitişik yazım; kısa kelime uzunun başında ve en az %60'ı olmalı: 'sofu' ↔ 'sofular' değil)."""
    if a == b or a.translate(_SES_KATLAMA) == b.translate(_SES_KATLAMA):
        return True
    kisa, uzun = sorted((a, b), key=len)
    if len(kisa) >= 4 and uzun.startswith(kisa) and len(kisa) / len(uzun) >= 0.6:
        return True
    return benzerlik(a, b) >= 0.5


def kapsama_benzerligi(ad1: str, ad2: str, yer_adlari: frozenset[str] = frozenset()) -> float:
    """Kısa adın ayırt edici kelimelerinin ne kadarı uzun adda var (0–1).

    'Deneme Mesih Paşa Camii' ↔ 'Deneme Camii' = 1.0; trigram bu durumda düşük kalır çünkü
    adlardan biri diğerine semt/kurucu adı ekler. Genel kelimeler ('Merkez', 'Yeni') ve
    yer_adlari (konumun mahalle/ilçe adı) ayırt edici sayılmaz: 'Örnek Ömer Hekim Camii' ↔
    'Örnek Merkez Camii' (Örnek = mahalle) eşleşmez.
    Yalnızca konum kanıtı (2C: adres noktasına yakınlık) olan yerde kullanılır.
    """
    k1, k2 = _kapsama_kelimeleri(ad1), _kapsama_kelimeleri(ad2)
    if not k1 or not k2:
        return 0.0
    kisa, uzun = sorted((k1, k2), key=len)
    ayirt_edici = [
        k for k in kisa if k not in _GENEL_KELIMELER and k not in yer_adlari and len(k) >= 3
    ]
    if not ayirt_edici:
        return 0.0
    if len(kisa) >= 2 and "".join(kisa) in "".join(uzun):
        return 1.0  # 'serpme evler' ↔ 'kaynarca serpmeevler'
    # Bitişik yazılmış ikililer de denenir: 'denemeevler' ↔ 'deneme evler'
    uzun_bicimler = uzun + [a + b for a, b in pairwise(uzun)]
    bulunan = sum(1 for k in ayirt_edici if any(_kelime_uyar(k, u) for u in uzun_bicimler))
    return bulunan / len(ayirt_edici)


def guven_puani(benzerlik_: float, ayni_mahalle: bool, tekil: bool) -> int | None:
    """Açıklanabilir basamaklar; None = aday değil.

    tekil: ilçede bu Diyanet kaydına güçlü benzeyen tek OSM noktası bu ve bu OSM noktasına
    güçlü benzeyen tek Diyanet kaydı bu (mahalle sınırları uyuşmasa bile anlamlı kanıt).
    """
    if ayni_mahalle and benzerlik_ >= TAM_BENZERLIK:
        return 95
    if ayni_mahalle and benzerlik_ >= GUCLU_BENZERLIK:
        return 85
    if tekil and benzerlik_ >= TAM_BENZERLIK:
        return 75
    if ayni_mahalle and benzerlik_ >= ADAY_ESIGI:
        return 65
    if tekil and benzerlik_ >= GUCLU_BENZERLIK:
        return 55
    return None


@dataclass(frozen=True)
class DiyanetAdayi:
    kimlik: str
    ad: str
    ilce_id: str
    mahalle: str | None


@dataclass(frozen=True)
class OsmAdayi:
    kimlik: str
    ad: str
    ilce_id: str
    mahalle: str | None
    enlem: float
    boylam: float


@dataclass(frozen=True)
class Eslesme:
    diyanet: DiyanetAdayi
    osm: OsmAdayi
    benzerlik: float
    ayni_mahalle: bool
    tekil: bool
    guven: int


@dataclass
class EslestirmeSonucu:
    eslesmeler: list[Eslesme]
    belirsiz: list[str]  # eşit güçte birden fazla aday yüzünden eşleştirilmeyen Diyanet kimlikleri


def eslestir(diyanetler: list[DiyanetAdayi], osmler: list[OsmAdayi]) -> EslestirmeSonucu:
    """İlçe ilçe aday çiftlerini puanlar, en güçlüden başlayarak bire bir eşleştirir."""
    osm_ilcede: dict[str, list[OsmAdayi]] = defaultdict(list)
    for o in osmler:
        osm_ilcede[o.ilce_id].append(o)

    adaylar: list[Eslesme] = []
    belirsiz: set[str] = set()
    diyanet_ilcede: dict[str, list[DiyanetAdayi]] = defaultdict(list)
    for d in diyanetler:
        diyanet_ilcede[d.ilce_id].append(d)

    for ilce_id, ilce_diyanet in diyanet_ilcede.items():
        ilce_osm = osm_ilcede.get(ilce_id, [])
        puanlar = {
            (d.kimlik, o.kimlik): ad_benzerligi(d.ad, o.ad) for d in ilce_diyanet for o in ilce_osm
        }
        guclu_d: dict[str, int] = defaultdict(int)
        guclu_o: dict[str, int] = defaultdict(int)
        for (dk, ok), b in puanlar.items():
            if b >= GUCLU_BENZERLIK:
                guclu_d[dk] += 1
                guclu_o[ok] += 1
        for d in ilce_diyanet:
            d_adaylari: list[Eslesme] = []
            for o in ilce_osm:
                b = puanlar[(d.kimlik, o.kimlik)]
                if b < ADAY_ESIGI:
                    continue
                ayni = mahalle_uyumlu(d.mahalle, o.mahalle)
                tekil = guclu_d[d.kimlik] == 1 and guclu_o[o.kimlik] == 1
                g = guven_puani(b, ayni, tekil)
                if g is not None:
                    d_adaylari.append(Eslesme(d, o, b, ayni, tekil, g))
            d_adaylari.sort(key=lambda e: (e.guven, e.benzerlik), reverse=True)
            if (
                len(d_adaylari) >= 2
                and d_adaylari[0].guven == d_adaylari[1].guven
                and abs(d_adaylari[0].benzerlik - d_adaylari[1].benzerlik) < 1e-9
            ):
                belirsiz.add(d.kimlik)
                continue
            adaylar.extend(d_adaylari)

    # Bir OSM noktasına iki farklı Diyanet kaydı eşit güçte talipse hiçbirine verilmez
    osm_talipleri: dict[str, list[Eslesme]] = defaultdict(list)
    for e in adaylar:
        osm_talipleri[e.osm.kimlik].append(e)
    cekismeli: set[tuple[str, str]] = set()
    for talipler in osm_talipleri.values():
        en_iyi = max((e.guven, round(e.benzerlik, 9)) for e in talipler)
        enler = [e for e in talipler if (e.guven, round(e.benzerlik, 9)) == en_iyi]
        if len({e.diyanet.kimlik for e in enler}) >= 2:
            for e in enler:
                cekismeli.add((e.diyanet.kimlik, e.osm.kimlik))
                belirsiz.add(e.diyanet.kimlik)

    adaylar.sort(key=lambda e: (e.guven, e.benzerlik), reverse=True)
    kullanilan_d: set[str] = set()
    kullanilan_o: set[str] = set()
    eslesmeler: list[Eslesme] = []
    for e in adaylar:
        if (e.diyanet.kimlik, e.osm.kimlik) in cekismeli:
            continue
        if e.diyanet.kimlik in kullanilan_d or e.osm.kimlik in kullanilan_o:
            continue
        kullanilan_d.add(e.diyanet.kimlik)
        kullanilan_o.add(e.osm.kimlik)
        eslesmeler.append(e)
    return EslestirmeSonucu(eslesmeler=eslesmeler, belirsiz=sorted(belirsiz - kullanilan_d))
