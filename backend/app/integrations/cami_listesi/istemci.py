"""Cami listesini sayfa sayfa okuyan HTTP istemcisi.

Nazik davranılır: tek iş parçacığı, küçük sayfalar, istekler arasında bekleme. Uygulama
çalışırken hiç kullanılmaz; yalnızca içe aktarma betiği çağırır. Adres ve kimlikler yerel
`.env` dosyasından, istek/yanıt alan adları yerel eşleme dosyasından gelir (`esleme.py`).
İlçe filtresi, il filtresiyle aynı süzgeç değerinin içine `&` ile eklenir.
"""

import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Ayarlar
from app.integrations.cami_listesi.esleme import alan_eslemesini_yukle
from app.integrations.temel import DisKaynakHatasi

KULLANICI_AJANI = "MescitBul-iceaktarici/0.1"
YENIDEN_DENENEN_KODLAR = frozenset({429, 500, 502, 503, 504})


@dataclass(frozen=True)
class CamiListesiBaglantiAyarlari:
    veri_url: str
    pano_kimligi: str
    il_filtre_alani: str
    ilce_filtre_alani: str

    @classmethod
    def ayarlardan(cls, ayarlar: Ayarlar) -> "CamiListesiBaglantiAyarlari":
        eksikler = [
            ad
            for ad, deger in (
                ("CAMI_LISTESI_URL", ayarlar.cami_listesi_url),
                ("CAMI_LISTESI_PANO_KIMLIGI", ayarlar.cami_listesi_pano_kimligi),
                ("CAMI_LISTESI_IL_FILTRE_ALANI", ayarlar.cami_listesi_il_filtre_alani),
                ("CAMI_LISTESI_ILCE_FILTRE_ALANI", ayarlar.cami_listesi_ilce_filtre_alani),
            )
            if not deger
        ]
        if eksikler:
            raise DisKaynakHatasi(
                "Cami listesi bağlantı ayarları eksik (.env): " + ", ".join(eksikler)
            )
        return cls(
            veri_url=str(ayarlar.cami_listesi_url),
            pano_kimligi=str(ayarlar.cami_listesi_pano_kimligi),
            il_filtre_alani=str(ayarlar.cami_listesi_il_filtre_alani),
            ilce_filtre_alani=str(ayarlar.cami_listesi_ilce_filtre_alani),
        )


@dataclass(frozen=True)
class CamiListesiSayfasi:
    offset: int
    kayitlar: list[dict[str, Any]]
    toplam: int
    devami_var: bool
    ham: dict[str, Any]


class CamiListesiIstemcisi:
    def __init__(
        self,
        baglanti: CamiListesiBaglantiAyarlari,
        http: httpx.Client,
        *,
        sayfa_boyutu: int = 200,
        bekleme_sn: float = 2.0,
        deneme_sayisi: int = 3,
        uyu: Callable[[float], None] = time.sleep,
        esleme: dict[str, Any] | None = None,
    ) -> None:
        if sayfa_boyutu <= 0:
            raise ValueError("sayfa_boyutu pozitif olmalı")
        self._baglanti = baglanti
        self._http = http
        self._sayfa_boyutu = sayfa_boyutu
        self._bekleme_sn = bekleme_sn
        self._deneme_sayisi = deneme_sayisi
        self._uyu = uyu
        esleme = esleme or alan_eslemesini_yukle()
        self._istek: dict[str, str] = esleme["istek"]
        self._yanit: dict[str, str] = esleme["yanit"]

    def sayfalari_getir(self, il: str, ilce: str | None = None) -> Iterator[CamiListesiSayfasi]:
        """Kaynak "devamı yok" diyene kadar sayfa sayfa okur.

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
                raise DisKaynakHatasi(f"offset={offset}: boş sayfa geldi ama devamı var deniyor.")
            offset += len(sayfa.kayitlar)

    def _sayfa_getir(self, il: str, ilce: str | None, offset: int) -> CamiListesiSayfasi:
        filtre = f"{self._baglanti.il_filtre_alani}={il}"
        if ilce:
            filtre += f"&{self._baglanti.ilce_filtre_alani}={ilce}"
        parametreler = {
            self._istek["suzgec"]: filtre,
            self._istek["pano"]: self._baglanti.pano_kimligi,
            self._istek["baslangic"]: str(offset),
            self._istek["adet"]: str(self._sayfa_boyutu),
        }
        yanit = self._istek_at(parametreler, offset)
        return self._yaniti_coz(yanit, offset)

    def _istek_at(self, parametreler: dict[str, str], offset: int) -> httpx.Response:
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
                        f"HTTP {yanit.status_code} (offset={offset}): {yanit.text[:200]}"
                    )
                son_hata = f"HTTP {yanit.status_code}"
            if deneme < self._deneme_sayisi:
                self._uyu(self._bekleme_sn * 2**deneme)
        raise DisKaynakHatasi(
            f"{self._deneme_sayisi} denemede yanıt alınamadı (offset={offset}): {son_hata}"
        )

    def _yaniti_coz(self, yanit: httpx.Response, offset: int) -> CamiListesiSayfasi:
        try:
            govde = yanit.json()
        except ValueError as hata:
            raise DisKaynakHatasi(f"offset={offset}: yanıt JSON değil") from hata
        if not isinstance(govde, dict):
            raise DisKaynakHatasi(f"offset={offset}: yanıt bir nesne değil")
        kayitlar = govde.get(self._yanit["kayitlar"])
        toplam = govde.get(self._yanit["toplam"])
        devami_var = govde.get(self._yanit["devami_var"])
        if not isinstance(kayitlar, list) or not all(isinstance(k, dict) for k in kayitlar):
            raise DisKaynakHatasi(f"offset={offset}: kayıt listesi beklenen biçimde değil")
        if not isinstance(toplam, int) or isinstance(toplam, bool):
            raise DisKaynakHatasi(f"offset={offset}: toplam kayıt sayısı tam sayı değil")
        if not isinstance(devami_var, bool):
            raise DisKaynakHatasi(f"offset={offset}: 'devamı var' alanı mantıksal değer değil")
        return CamiListesiSayfasi(
            offset=offset, kayitlar=kayitlar, toplam=toplam, devami_var=devami_var, ham=govde
        )
