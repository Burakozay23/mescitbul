"""MetroMescit testleri için uydurma hat sayfaları (gerçek sitenin gömülü veri yapısıyla).

Depoya gerçek MetroMescit verisi konmaz; adlar ve kimlikler uydurmadır.
"""

import json
from typing import Any


def durak(kimlik: str, ad: str, sira: int, fiziksel: str, **alanlar: Any) -> dict[str, Any]:
    return {
        "id": kimlik,
        "line_id": "hat-kimligi",
        "name": ad,
        "order_index": sira,
        "physical_station_id": fiziksel,
        "slug": f"{ad.lower()}-durak",
        "floor_description": None,
        "direction_notes": None,
        "notes": None,
        "is_underground": True,
        "needs_turnstile_exit": None,
        **alanlar,
    }


def fiziksel(kimlik: str, ad: str, durum: str = "yes", **alanlar: Any) -> dict[str, Any]:
    return {
        "id": kimlik,
        "name": ad,
        "has_wudu": None,
        "wudu_location": None,
        "verified_at": "2026-04-01T00:00:00+00:00",
        "prayer_room_status": durum,
        "prayer_not_recommended": False,
        "verification_source": "verified",
        "prayer_room_active": True,
        **alanlar,
    }


def hat_sayfasi(duraklar: list[dict[str, Any]], fizikseller: list[dict[str, Any]]) -> str:
    """Gerçek sayfadaki gibi: veri birden çok `self.__next_f.push` parçasına bölünmüş."""
    yuk = json.dumps(
        {
            "stations": duraklar,
            "physicalById": {f["id"]: f for f in fizikseller},
            "nearbyByStation": {},
        },
        ensure_ascii=False,
    )
    orta = len(yuk) // 2
    parcalar = ['1:["$","div",null,{}]\n', "2:" + yuk[:orta], yuk[orta:] + "\n"]
    betikler = "".join(
        f"<script>self.__next_f.push([1,{json.dumps(p, ensure_ascii=False)}])</script>"
        for p in parcalar
    )
    return f"<html><body><main>…</main>{betikler}</body></html>"


ANA_SAYFA = (
    '<a href="/tr">Ana</a><a href="/tr/hat/mr">Marmaray</a>'
    '<a href="/tr/hat/m1">M1</a><a href="/tr/hat/mr">tekrar</a>'
)

# Deneme: iki hattın paylaştığı istasyon (mescit var, abdest var)
# Örnek Çarşı: mescit yok · Kıyı: mescit var ama açılmamış
# Sahil: yalnızca Marmaray · Uzak: il sınırı dışında · Kayıp: OSM'de yok
FIZIKSELLER = [
    fiziksel("f-deneme", "Deneme", has_wudu=True),
    fiziksel("f-ornek", "Örnek Çarşı", "no"),
    fiziksel("f-kiyi", "Kıyı", prayer_room_active=False),
    fiziksel("f-sahil", "Sahil", verification_source="hearsay"),
    fiziksel("f-uzak", "Uzak"),
    fiziksel("f-kayip", "Kayıp", "yes"),
]


def hat_sayfalari() -> dict[str, str]:
    m1 = [
        durak("d1", "Örnek Çarşı", 0, "f-ornek"),
        durak("d2", "Deneme", 1, "f-deneme", floor_description="1 kat yukarıda"),
        durak("d3", "Kıyı", 2, "f-kiyi"),
        durak("d4", "Uzak", 3, "f-uzak"),
        durak("d5", "Kayıp", 4, "f-kayip"),
    ]
    mr = [
        durak("r1", "Deneme", 0, "f-deneme", notes="Turnikeden çıkın"),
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
