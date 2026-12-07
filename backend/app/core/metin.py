"""Türkçe metin yardımcıları.

`tr_normalize`, veritabanındaki `tr_normalize()` SQL fonksiyonunun (ilk göç) birebir Python
karşılığıdır; ikisinin aynı sonucu verdiği entegrasyon testiyle doğrulanır. Aynı metin iki
tarafta farklı normalleşirse aynı kayıt iki farklı kimlik alır.
"""

import re
import unicodedata

_BUYUKTEN_KUCUGE = str.maketrans("İIÇĞÖŞÜÂÎÛ", "iıçğöşüâîû")
_AKSAN_KATLAMA = str.maketrans("çğıöşüâîû", "cgiosuaiu", "̇")
_BOSLUK = re.compile(r"\s+")

_TR_BUYUK = str.maketrans("iı", "İI")
_TR_KUCUK = str.maketrans("İI", "iı")


def tr_normalize(metin: str) -> str:
    """Arama ve kimlik için: Türkçe küçük harf, aksansız, tek boşluklu.

    SQL karşılığıyla aynı adımlar: NFC → Türkçe büyük harfleri küçült → yalnızca ASCII
    harfleri küçült → aksanları katla (birleşik noktayı sil) → boşlukları teke indir.
    """
    s = unicodedata.normalize("NFC", metin).translate(_BUYUKTEN_KUCUGE)
    s = "".join(c.lower() if "A" <= c <= "Z" else c for c in s)
    s = s.translate(_AKSAN_KATLAMA)
    return _BOSLUK.sub(" ", s).strip()


def tr_kucuk(metin: str) -> str:
    """Türkçe kurallarıyla küçük harf (I → ı, İ → i)."""
    return metin.translate(_TR_KUCUK).lower()


def tr_buyuk(metin: str) -> str:
    """Türkçe kurallarıyla büyük harf (i → İ, ı → I)."""
    return metin.translate(_TR_BUYUK).upper()


def tr_baslik(kelime: str) -> str:
    """Kelimenin ilk harfini büyük, kalanını küçük yapar (Türkçe kurallarıyla).

    Harf olmayan baştaki karakterler korunur: "(KILLIYUSUF)" → "(Killiyusuf)".
    """
    kucuk = tr_kucuk(kelime)
    for i, karakter in enumerate(kucuk):
        if karakter.isalpha():
            return kucuk[:i] + tr_buyuk(karakter) + kucuk[i + 1 :]
    return kucuk
