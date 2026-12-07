"""Diyanet cami bilgileri tablosunu sayfa sayfa okuyan HTTP istemcisi.

Bu servis Diyanet'in yayınladığı bir API değildir; bu yüzden nazik davranılır: tek iş
parçacığı, küçük sayfalar, istekler arasında bekleme. Uygulama çalışırken hiç kullanılmaz;
yalnızca içe aktarma betiği çağırır.

Doğrulanan davranışlar (gerçek isteklerle):
- Yanıt: {data, total_count, has_more, offset, limit, ...}
- İlçe filtresi `filters` değerinin içine `&` ile eklenir:
  "<il_alani>=İstanbul&<ilce_alani>=Pendik". Ayrı bir sorgu parametresi olarak verilirse
  sessizce yok sayılır.
"""

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Ayarlar
from app.integrations.temel import DisKaynakHatasi

KULLANICI_AJANI = "MescitBul-iceaktarici/0.1"
YENIDEN_DENENEN_KODLAR = frozenset({429, 500, 502, 503, 504})


@dataclass(frozen=True)
class DiyanetBaglantiAyarlari:
    veri_url: str
    pano_kimligi: str
    il_filtre_alani: str
    ilce_filtre_alani: str

    @classmethod
    def ayarlardan(cls, ayarlar: Ayarlar) -> "DiyanetBaglantiAyarlari":
        eksikler = [
            ad
            for ad, deger in (
                ("DIYANET_VERI_URL", ayarlar.diyanet_veri_url),
                ("DIYANET_PANO_KIMLIGI", ayarlar.diyanet_pano_kimligi),
                ("DIYANET_IL_FILTRE_ALANI", ayarlar.diyanet_il_filtre_alani),
                ("DIYANET_ILCE_FILTRE_ALANI", ayarlar.diyanet_ilce_filtre_alani),
            )
            if not deger
        ]
        if eksikler:
            raise DisKaynakHatasi("Diyanet bağlantı ayarları eksik (.env): " + ", ".join(eksikler))
        return cls(
            veri_url=str(ayarlar.diyanet_veri_url),
            pano_kimligi=str(ayarlar.diyanet_pano_kimligi),
            il_filtre_alani=str(ayarlar.diyanet_il_filtre_alani),
            ilce_filtre_alani=str(ayarlar.diyanet_ilce_filtre_alani),
        )


@dataclass(frozen=True)
class DiyanetSayfasi:
    offset: int
    kayitlar: list[dict[str, Any]]
    toplam: int
    devami_var: bool
    ham: dict[str, Any]


class DiyanetIstemcisi:
    def __init__(
        self,
        baglanti: DiyanetBaglantiAyarlari,
        http: httpx.Client,
        *,
        sayfa_boyutu: int = 200,
        bekleme_sn: float = 2.0,
        deneme_sayisi: int = 3,
        uyu: Callable[[float], None] = time.sleep,
    ) -> None:
        if sayfa_boyutu <= 0:
            raise ValueError("sayfa_boyutu pozitif olmalı")
        self._baglanti = baglanti
        self._http = http
        self._sayfa_boyutu = sayfa_boyutu
        self._bekleme_sn = bekleme_sn
        self._deneme_sayisi = deneme_sayisi
        self._uyu = uyu

    def sayfalari_getir(self, il: str, ilce: str | None = None) -> Iterator[DiyanetSayfasi]:
        """`has_more` false olana kadar sayfa sayfa okur.

        Beklenmeyen durumlarda (boş sayfa ama devamı var, toplamın aşılması) sonsuz döngüye
        girmek yerine hata fırlatır.
        """
        offset = 0
        okunan = 0
        ilk_toplam: int | None = None
        while True:
            if offset:
                self._uyu(self._bekleme_sn)
            sayfa = self._sayfa_getir(il, ilce, offset)
            if ilk_toplam is None:
                ilk_toplam = sayfa.toplam
            elif sayfa.toplam != ilk_toplam:
                raise DisKaynakHatasi(
                    f"Okuma sırasında toplam kayıt sayısı değişti: {ilk_toplam} → {sayfa.toplam}"
                )
            okunan += len(sayfa.kayitlar)
            if okunan > ilk_toplam:
                raise DisKaynakHatasi(
                    f"Okunan kayıt ({okunan}) toplamı ({ilk_toplam}) aştı; sayfalama tutarsız."
                )
            yield sayfa
            if not sayfa.devami_var:
                return
            if not sayfa.kayitlar:
                raise DisKaynakHatasi(f"offset={offset}: boş sayfa geldi ama has_more=true.")
            offset += len(sayfa.kayitlar)

    def _sayfa_getir(self, il: str, ilce: str | None, offset: int) -> DiyanetSayfasi:
        filtre = f"{self._baglanti.il_filtre_alani}={il}"
        if ilce:
            filtre += f"&{self._baglanti.ilce_filtre_alani}={ilce}"
        parametreler = {
            "filters": filtre,
            "dashboard": self._baglanti.pano_kimligi,
            "offset": str(offset),
            "limit": str(self._sayfa_boyutu),
        }
        yanit = self._istek_at(parametreler)
        return self._yaniti_coz(yanit, offset)

    def _istek_at(self, parametreler: dict[str, str]) -> httpx.Response:
        son_hata = ""
        for deneme in range(1, self._deneme_sayisi + 1):
            try:
                yanit = self._http.get(
                    self._baglanti.veri_url,
                    params=parametreler,
                    headers={"User-Agent": KULLANICI_AJANI},
                )
            except httpx.TransportError as hata:
                son_hata = f"bağlantı hatası: {hata}"
            else:
                if yanit.status_code == 200:
                    return yanit
                if yanit.status_code not in YENIDEN_DENENEN_KODLAR:
                    raise DisKaynakHatasi(
                        f"HTTP {yanit.status_code} (offset={parametreler['offset']}): "
                        f"{yanit.text[:200]}"
                    )
                son_hata = f"HTTP {yanit.status_code}"
            if deneme < self._deneme_sayisi:
                self._uyu(self._bekleme_sn * 2**deneme)
        raise DisKaynakHatasi(
            f"{self._deneme_sayisi} denemede yanıt alınamadı (offset={parametreler['offset']}): "
            f"{son_hata}"
        )

    @staticmethod
    def _yaniti_coz(yanit: httpx.Response, offset: int) -> DiyanetSayfasi:
        try:
            govde = yanit.json()
        except ValueError as hata:
            raise DisKaynakHatasi(f"offset={offset}: yanıt JSON değil") from hata
        if not isinstance(govde, dict):
            raise DisKaynakHatasi(f"offset={offset}: yanıt bir nesne değil")
        kayitlar = govde.get("data")
        toplam = govde.get("total_count")
        devami_var = govde.get("has_more")
        if not isinstance(kayitlar, list) or not all(isinstance(k, dict) for k in kayitlar):
            raise DisKaynakHatasi(f"offset={offset}: 'data' bir nesne listesi değil")
        if not isinstance(toplam, int) or isinstance(toplam, bool):
            raise DisKaynakHatasi(f"offset={offset}: 'total_count' tam sayı değil")
        if not isinstance(devami_var, bool):
            raise DisKaynakHatasi(f"offset={offset}: 'has_more' mantıksal değer değil")
        return DiyanetSayfasi(
            offset=offset, kayitlar=kayitlar, toplam=toplam, devami_var=devami_var, ham=govde
        )
