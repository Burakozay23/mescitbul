"""İstasyon listesi testleri için uydurma hat sayfaları.

Sayfa yapısı ve alan adları uydurma eşleme dosyasındaki gibidir
(tests/veri/istasyon_listesi_ornek.json); adlar ve kimlikler de uydurmadır.
"""

import json
from typing import Any

from app.integrations.istasyon_listesi.esleme import IstasyonEslemesi, eslemeyi_yukle


def esleme() -> IstasyonEslemesi:
    return eslemeyi_yukle()


def durak(kimlik: str, ad: str, sira: int, fiziksel: str, **alanlar: Any) -> dict[str, Any]:
    return {
        "kimlik": kimlik,
        "ad": ad,
        "sira": sira,
        "fiziksel": fiziksel,
        "slug": f"{ad.lower()}-durak",
        "kat": None,
        "tarif": None,
        "notlar": None,
        "yer_altinda": True,
        "turnike_cikisi": None,
        **alanlar,
    }


def fiziksel(kimlik: str, ad: str, durum: str = "V", **alanlar: Any) -> dict[str, Any]:
    return {
        "ad": ad,
        "abdest": None,
        "abdest_yeri": None,
        "dogrulama_zamani": "2026-04-01T00:00:00+00:00",
        "durum": durum,
        "onerilmez": False,
        "dogrulama_kaynagi": "yerinde",
        "aktif": True,
        "_kimlik": kimlik,
        **alanlar,
    }


def hat_sayfasi(duraklar: list[dict[str, Any]], fizikseller: list[dict[str, Any]]) -> str:
    """Veri birden çok gömülü parçaya bölünmüş bir sayfa üretir."""
    yuk = json.dumps(
        {"duraklar": duraklar, "binalar": {f["_kimlik"]: f for f in fizikseller}},
        ensure_ascii=False,
    )
    orta = len(yuk) // 2
    parcalar = ["1:{}\n", "2:" + yuk[:orta], yuk[orta:] + "\n"]
    betikler = "".join(
        f"<script>veri.ekle({json.dumps(p, ensure_ascii=False)})</script>" for p in parcalar
    )
    return f"<html><body><main>…</main>{betikler}</body></html>"


ANA_SAYFA = (
    '<a href="/ana">Ana</a><a href="/hatlar/mr">Marmaray</a>'
    '<a href="/hatlar/m1">M1</a><a href="/hatlar/mr">tekrar</a>'
)

# Deneme: iki hattın paylaştığı istasyon (mescit var, abdest var)
# Örnek Çarşı: mescit yok · Kıyı: mescit var ama açılmamış
# Sahil: yalnızca Marmaray · Uzak: il sınırı dışında · Kayıp: OSM'de yok
FIZIKSELLER = [
    fiziksel("f-deneme", "Deneme", abdest=True),
    fiziksel("f-ornek", "Örnek Çarşı", "Y"),
    fiziksel("f-kiyi", "Kıyı", aktif=False),
    fiziksel("f-sahil", "Sahil", dogrulama_kaynagi="bildirim"),
    fiziksel("f-uzak", "Uzak"),
    fiziksel("f-kayip", "Kayıp", "V"),
]


def hat_sayfalari() -> dict[str, str]:
    m1 = [
        durak("d1", "Örnek Çarşı", 0, "f-ornek"),
        durak("d2", "Deneme", 1, "f-deneme", kat="1 kat yukarıda"),
        durak("d3", "Kıyı", 2, "f-kiyi"),
        durak("d4", "Uzak", 3, "f-uzak"),
        durak("d5", "Kayıp", 4, "f-kayip"),
    ]
    mr = [
        durak("r1", "Deneme", 0, "f-deneme", notlar="Turnikeden çıkın"),
        durak("r2", "Sahil", 1, "f-sahil"),
    ]
    return {"mr": hat_sayfasi(mr, FIZIKSELLER), "m1": hat_sayfasi(m1, FIZIKSELLER)}


def osm_istasyon(
    kimlik: int, ad: str, enlem: float, boylam: float, **etiket: str
) -> dict[str, Any]:
    return {
        "type": "node",
        "id": kimlik,
        "lat": enlem,
        "lon": boylam,
        "tags": {"railway": "station", "public_transport": "station", "name": ad, **etiket},
    }


OSM_ISTASYONLARI = [
    osm_istasyon(1, "Deneme", 40.900, 29.220, station="subway", subway="yes"),
    osm_istasyon(2, "Deneme", 40.901, 29.221, train="yes", network="Marmaray"),
    osm_istasyon(3, "Sahil", 40.900, 29.350, train="yes", network="Marmaray"),
    osm_istasyon(4, "Sahil", 40.900, 29.250, station="subway"),  # aynı ad, metro: seçilmemeli
    osm_istasyon(5, "Uzak", 40.990, 29.000, station="subway"),  # ilçe sınırları dışında
    osm_istasyon(6, "Teleferik", 40.910, 29.230, station="funicular"),
]
