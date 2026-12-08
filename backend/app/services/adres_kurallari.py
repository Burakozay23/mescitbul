"""2C: adres → koordinat → yakındaki OSM camisi kararları (veritabanından bağımsız).

İlke: Yayınlanabilir puan (≥ 65) yalnızca İKİ bağımsız kanıt birleşince verilir:
  1) adresin geokodlandığı nokta,
  2) o noktanın yakınında, adı benzeyen bir OSM camisi (koordinat o camiden alınır).
Yalnızca adresten bulunan nokta gizli kalır: Türkiye'de geokodlama çoğu zaman kapı yerine
sokak düzeyinde sonuç verir; kullanıcıyı yanlış yere göndermemek için yayınlanmaz.
"""

from dataclasses import dataclass

from app.services.eslestirme_kurallari import ADAY_ESIGI, ad_benzerligi, kapsama_benzerligi


def ad_puani(diyanet_adi: str, osm_adi: str, yer_adlari: frozenset[str] = frozenset()) -> float:
    """Trigram benzerliği ile kapsamanın büyüğü: konum kanıtı varken ad farklı yazılmış
    ya da semt/kurucu adı eklenmiş olabilir ('Deneme Efendi' ↔ 'Örnekli Deneme Efendi')."""
    return max(
        ad_benzerligi(diyanet_adi, osm_adi),
        kapsama_benzerligi(diyanet_adi, osm_adi, yer_adlari),
    )


# Geokodlama hassasiyetine göre camiyi arama yarıçapı (metre)
ARAMA_YARICAPI_M = {"ev": 150, "yol": 300}


@dataclass(frozen=True)
class YakinCami:
    kimlik: str
    ad: str
    enlem: float
    boylam: float
    mesafe_m: float


@dataclass(frozen=True)
class AdresKarari:
    guven: int
    yontem: str  # "osm_eslesme" (koordinat OSM camisinden) | "geokod" (adres noktasından)
    enlem: float
    boylam: float
    osm_kimligi: str | None
    osm_adi: str | None
    benzerlik: float | None
    mesafe_m: float | None


def adres_karari(
    cami_adi: str,
    hassasiyet: str,
    geokod_enlem: float,
    geokod_boylam: float,
    yakin_camiler: list[YakinCami],
    yer_adlari: frozenset[str] = frozenset(),
) -> AdresKarari | None:
    """hassasiyet: 'ev' (kapı/bina), 'yol' (sokak), diğerleri kullanılmaz.

    yakin_camiler: geokod noktasına ARAMA_YARICAPI_M[hassasiyet] içindeki eşleşmemiş OSM
    camileri (mesafeye göre sıralı olması gerekmez).
    yer_adlari: konumun mahalle/ilçe kelimeleri; adda ayırt edici sayılmaz.
    """
    yaricap = ARAMA_YARICAPI_M.get(hassasiyet)
    if yaricap is None:
        return None
    adaylar = [c for c in yakin_camiler if c.mesafe_m <= yaricap]
    puanli = sorted(
        ((ad_puani(cami_adi, c.ad, yer_adlari), c) for c in adaylar),
        key=lambda x: (-x[0], x[1].mesafe_m),
    )
    if puanli and puanli[0][0] >= ADAY_ESIGI:
        en_iyi_b, en_iyi = puanli[0]
        # Eşit benzerlikte ikinci bir cami varsa hangisi olduğu belirsiz
        if len(puanli) >= 2 and abs(puanli[1][0] - en_iyi_b) < 1e-9:
            return None
        return AdresKarari(
            guven=80 if hassasiyet == "ev" else 75,
            yontem="osm_eslesme",
            enlem=en_iyi.enlem,
            boylam=en_iyi.boylam,
            osm_kimligi=en_iyi.kimlik,
            osm_adi=en_iyi.ad,
            benzerlik=en_iyi_b,
            mesafe_m=en_iyi.mesafe_m,
        )
    if hassasiyet == "ev" and len(adaylar) == 1:
        # Yakında tek cami var ama adı benzemiyor: muhtemel ama yayınlanmaz
        tek = adaylar[0]
        return AdresKarari(
            guven=60,
            yontem="osm_eslesme",
            enlem=tek.enlem,
            boylam=tek.boylam,
            osm_kimligi=tek.kimlik,
            osm_adi=tek.ad,
            benzerlik=puanli[0][0],
            mesafe_m=tek.mesafe_m,
        )
    return AdresKarari(
        guven=50 if hassasiyet == "ev" else 30,
        yontem="geokod",
        enlem=geokod_enlem,
        boylam=geokod_boylam,
        osm_kimligi=None,
        osm_adi=None,
        benzerlik=None,
        mesafe_m=None,
    )
