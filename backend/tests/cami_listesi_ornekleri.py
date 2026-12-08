"""Testler için uydurma cami listesi kayıtları.

Alan kimlikleri uydurma eşleme dosyasından (tests/veri/cami_listesi_ornek.json) gelir; depoda
gerçek kaynak verisi bulunmaz.
"""

from typing import Any

from app.integrations.cami_listesi.esleme import alan_eslemesini_yukle


def ornek_kayit(
    ad: str = "DENEME C.",
    ilce: str = "Pendik",
    adres: str | None = "Örnek Mahallesi Deneme Sokak No: 1 Pendik / İstanbul",
    il: str = "İstanbul",
    **ozellikler: str,
) -> dict[str, Any]:
    """Tüm özellikleri varsayılan olarak 'Hayır' olan bir ham kayıt üretir.

    Özellik değeri anahtarıyla verilebilir: ornek_kayit(kadinlar_bolumu="Evet").
    """
    esleme = alan_eslemesini_yukle()
    temel = {v: k for k, v in esleme["temel_alanlar"].items()}
    kayit: dict[str, Any] = {
        temel["il"]: il,
        temel["ilce"]: ilce,
        temel["ad"]: ad,
        temel["adres"]: adres,
    }
    for alan, bilgi in esleme["ozellikler"].items():
        kayit[alan] = ozellikler.get(bilgi["anahtar"], "Hayır")
    return kayit


def ozellik_alani(anahtar: str) -> str:
    for alan, bilgi in alan_eslemesini_yukle()["ozellikler"].items():
        if bilgi["anahtar"] == anahtar:
            return str(alan)
    raise KeyError(anahtar)
