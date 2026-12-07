"""Diyanet ham kaydını ortak `NormalizeKayit` biçimine çevirir.

Kurallar, 7 Aralık 2026'da indirilen İstanbul verisinin (3.644 kayıt) analizine dayanır:
- Tüm kayıtlarda aynı 13 alan var; özellik değerleri yalnızca "Evet"/"Hayır".
- Adlar büyük harfle ve kısaltmalı yazılır: "C." (Camii), "MH." (Mahallesi), "MESCİDİ".
- Aynı ilçede aynı adlı iki kayıt yok; bu yüzden kalıcı kimlik il + ilçe + ad'dan üretilir.
- Adreslerin büyük çoğunluğu "<Mahalle> Mahallesi ..." biçiminde başlar.
"""

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.metin import tr_baslik, tr_buyuk, tr_normalize
from app.integrations.temel import DogrulamaHatasi, NormalizeKayit

ESLEME_DOSYASI = Path(__file__).with_name("alan_eslemesi.json")

# Ad içindeki kısaltmaların açılımı (karşılaştırma büyük harfle yapılır).
_KISALTMALAR = {
    "C.": "Camii",
    "MH.": "Mahallesi",
    "SİT.": "Sitesi",
    "HAST.": "Hastanesi",
}
# Noktadan sonra boşluksuz gelen harf: "MH.C." → "MH. C."
_NOKTADAN_SONRA_HARF = re.compile(r"\.(?=[^\s.\d)])")
_BOSLUK = re.compile(r"\s+")
# Büyük harfe çevrilmiş adreste aranır: "Mahallesi", "MAHALLESİ", "Mah.", "mah", "MH."
_MAHALLE = re.compile(r"^(?P<ad>.+?)\s*(?:MAHALLES[İI](?=\s|$|\d)|MAH\.|MH\.|MAH(?=\s|$))")
_MAHALLE_EN_COK_KELIME = 4
_MESCIT_KELIMESI = re.compile(r"^\d*\.?MESC[İI]")
# Sona bitişik yazılmış "C.": "HZ.OSMANC." → "HZ. OSMAN C."
_SONA_BITISIK_CAMI = re.compile(r"(?<=[A-ZÇĞİÖŞÜ]{3})C\.$")


@lru_cache
def alan_eslemesini_yukle(yol: Path = ESLEME_DOSYASI) -> dict[str, Any]:
    veri = json.loads(yol.read_text(encoding="utf-8"))
    if not isinstance(veri, dict):
        raise ValueError(f"{yol} bir JSON nesnesi değil")
    return veri


def dis_kimlik_uret(il: str, ilce: str, ad_ham: str) -> str:
    """Diyanet kayıt kimliği vermediği için il + ilçe + ham ad özetinden üretilir.

    Ham ad kullanılır; görünen adın biçimlendirmesi değişse bile kimlik değişmez.
    """
    anahtar = "|".join(tr_normalize(p) for p in (il, ilce, ad_ham))
    return hashlib.sha256(anahtar.encode("utf-8")).hexdigest()


def icerik_ozeti(ham: dict[str, Any]) -> str:
    """Ham kaydın değişip değişmediğini anlamak için alan sırasından bağımsız özet."""
    metin = json.dumps(ham, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


def gorunen_ad(ad_ham: str) -> str:
    """'YEŞİLCE MH.HALİLURRAHMAN C.' → 'Yeşilce Mahallesi Halilurrahman Camii'."""
    # "EMLAK KONUT C.." gibi çift noktalar teke indirilir
    tek_nokta = re.sub(r"\.{2,}", ".", ad_ham.strip())
    temiz = _BOSLUK.sub(" ", _NOKTADAN_SONRA_HARF.sub(". ", tek_nokta))
    kelimeler = temiz.split(" ")
    son = tr_buyuk(kelimeler[-1])
    if son not in _KISALTMALAR and _SONA_BITISIK_CAMI.search(son):
        kelimeler[-1:] = [kelimeler[-1][:-2], "C."]
    sonuc: list[str] = []
    for i, kelime in enumerate(kelimeler):
        buyuk = tr_buyuk(kelime)
        son_kelime = i == len(kelimeler) - 1
        if buyuk in _KISALTMALAR:
            sonuc.append(_KISALTMALAR[buyuk])
        elif buyuk == "C" and son_kelime and len(kelimeler) > 1:
            # 27 kayıtta sondaki "C" noktasız yazılmış
            sonuc.append("Camii")
        else:
            sonuc.append(tr_baslik(kelime))
    return " ".join(sonuc)


def ibadet_yeri_turu(ad_ham: str) -> str:
    """Tür, adın son kelimesinden çıkarılır: '... MESCİDİ' → mescit, diğerleri cami.

    Yalnızca son kelimeye bakılır; 'MESCİD-İ AKSA C.' bir camidir. Sondaki numara ve
    parantez atlanır: 'YAZICI MESCİDİ 1', 'HARBİ MESCİDİ (KILLIYUSUF)' → mescit.
    """
    kelimeler = [
        k for k in ad_ham.strip().split(" ") if k and not k.isdigit() and not k.startswith("(")
    ]
    son = tr_buyuk(kelimeler[-1]) if kelimeler else ""
    return "mescit" if _MESCIT_KELIMESI.match(son) else "cami"


def mahalle_cikar(adres: str) -> str | None:
    """Adresin başındaki mahalle adını döndürür; emin olunamazsa None (uydurulmaz)."""
    temiz = adres.strip()
    eslesme = _MAHALLE.match(tr_buyuk(temiz))
    if not eslesme:
        return None
    # Büyük harfe çevirme uzunluğu değiştirmez; aynı aralık özgün metinden alınır
    ad = temiz[: eslesme.end("ad")].strip(" .,-/")
    kelimeler = ad.split()
    if not kelimeler or len(kelimeler) > _MAHALLE_EN_COK_KELIME:
        return None
    if ad == tr_buyuk(ad) or ad == ad.lower():
        ad = " ".join(tr_baslik(k) for k in kelimeler)
    return f"{ad} Mahallesi"


def normalize_et(
    ham: dict[str, Any], esleme: dict[str, Any] | None = None
) -> NormalizeKayit | DogrulamaHatasi:
    esleme = esleme or alan_eslemesini_yukle()
    temel: dict[str, str] = {v: k for k, v in esleme["temel_alanlar"].items()}
    degerler = {ad: ham.get(alan) for ad, alan in temel.items()}

    eksikler = [
        ad for ad in ("il", "ilce", "ad") if not isinstance(degerler[ad], str) or not degerler[ad]
    ]
    if eksikler:
        return DogrulamaHatasi("eksik_alan", {"alanlar": eksikler, "ham": ham})

    il = str(degerler["il"]).strip()
    ilce = str(degerler["ilce"]).strip()
    ad_ham = _BOSLUK.sub(" ", str(degerler["ad"]).strip())
    dis_kimlik = dis_kimlik_uret(il, ilce, ad_ham)

    adres_ham = degerler["adres"]
    adres = _BOSLUK.sub(" ", adres_ham).strip() if isinstance(adres_ham, str) else None

    donusum: dict[str, bool] = esleme["deger_donusumu"]
    ozellikler: dict[str, bool] = {}
    for alan, bilgi in esleme["ozellikler"].items():
        deger = ham.get(alan)
        if deger not in donusum:
            return DogrulamaHatasi(
                "gecersiz_ozellik_degeri",
                {"ozellik": bilgi["anahtar"], "deger": deger},
                dis_kimlik=dis_kimlik,
            )
        ozellikler[bilgi["anahtar"]] = donusum[deger]

    return NormalizeKayit(
        dis_kimlik=dis_kimlik,
        il_adi=il,
        ilce_adi=ilce,
        ad=gorunen_ad(ad_ham),
        ad_ham=ad_ham,
        ibadet_yeri_turu=ibadet_yeri_turu(ad_ham),
        adres=adres or None,
        mahalle=mahalle_cikar(adres) if adres else None,
        ozellikler=ozellikler,
    )
