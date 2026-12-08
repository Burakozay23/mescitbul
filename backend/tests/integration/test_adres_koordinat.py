"""2C (adres → koordinat → yakındaki OSM camisi) gerçek PostGIS'e karşı testleri.

Geokodlayıcı yerine sabit yanıtlı sahte bir nesne kullanılır; harita
test_osm_eslestirme.py'deki uydurma haritadır.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session

from app.integrations.osm.nominatim import GeokodSonucu
from app.models import DisKaynakKaydi, Konum
from app.models.konum import HERKESE_ACIK_KOSUL
from app.services.adres_koordinat import AdresKoordinatServisi
from app.services.ice_aktarma import CamiListesiIceAktarmaServisi
from app.services.koordinat_eslestirme import KoordinatEslestirmeServisi
from app.services.osm_yukleme import OsmYuklemeServisi
from tests.cami_listesi_ornekleri import ornek_kayit
from tests.integration.test_osm_eslestirme import IBADET_YERLERI, SINIRLAR

pytestmark = pytest.mark.entegrasyon


def _geokod(enlem: float, boylam: float, ilce: str, rank: int = 26) -> GeokodSonucu:
    return GeokodSonucu(enlem, boylam, rank, ilce, None, None, None)


class SahteGeokodlayici:
    def __init__(self) -> None:
        self.sorgular: list[tuple[str, str]] = []
        self.yanitlar = {
            # node/101 "Deneme Camii" (40.90, 29.22) noktasına ~110 m
            ("1 Deneme Sokağı", "Pendik"): _geokod(40.901, 29.22, "Pendik"),
            # Aynı adlı yol başka ilçede bulundu → reddedilmeli
            ("Sahil Yolu", "Tuzla"): _geokod(40.90, 29.21, "Pendik"),
            # Yalnızca liste yazımıyla bulunur; yakında cami yok
            ("Yalnız Sokak", "Pendik"): _geokod(40.94, 29.29, "Pendik"),
        }

    def yapili_ara(self, sokak: str, ilce: str, il: str) -> GeokodSonucu | None:
        self.sorgular.append((sokak, ilce))
        return self.yanitlar.get((sokak, ilce))


@pytest.fixture
def oturum(motor: Engine) -> Iterator[Session]:
    with Session(motor) as s:
        yield s
    with motor.begin() as b:
        b.execute(
            text(
                "TRUNCATE senkronizasyon_sorunlari, dis_kaynak_kayitlari, "
                "senkronizasyon_calismalari, konum_ozellik_degerleri, konumlar, mahalleler CASCADE"
            )
        )
        b.execute(text("UPDATE ilceler SET sinir = NULL"))


def _hazirla(oturum: Session) -> None:
    CamiListesiIceAktarmaServisi(oturum).calistir(
        [
            ornek_kayit(ad="ÖRNEK MH.DENEME C.", adres="Örnek Mahallesi Deneme Sokak No: 1"),
            ornek_kayit(ad="BİRİNCİ DENEME C.", ilce="Tuzla", adres="Kıyı Mahallesi Sahil Yolu"),
            ornek_kayit(ad="YALNIZ C.", adres="Deneme Mahallesi Yalnız Sokak"),
            ornek_kayit(ad="KAYIP C.", adres="Örnek Mahallesi Kayıp Sokak No: 3"),
        ],
        il="İstanbul",
        beklenen_toplam=4,
    )
    OsmYuklemeServisi(oturum).calistir(
        il="İstanbul", sinirlar=SINIRLAR, ibadet_yerleri=IBADET_YERLERI
    )


def _konum(oturum: Session, ad: str) -> Konum:
    return oturum.scalars(select(Konum).where(Konum.ad == ad)).one()


def _boylam(oturum: Session, konum: Konum) -> float:
    deger = oturum.scalar(
        select(func.ST_X(func.ST_GeomFromWKB(func.ST_AsBinary(Konum.geom)))).where(
            Konum.id == konum.id
        )
    )
    assert deger is not None
    return float(deger)


def _osm_bagli(oturum: Session) -> int:
    return int(
        oturum.scalar(
            select(func.count())
            .select_from(DisKaynakKaydi)
            .where(DisKaynakKaydi.kaynak == "osm", DisKaynakKaydi.konum_id.is_not(None))
        )
        or 0
    )


def test_adres_sonuclari(oturum: Session, tmp_path: Path) -> None:
    _hazirla(oturum)
    geokod = SahteGeokodlayici()
    rapor = AdresKoordinatServisi(oturum, geokod).calistir(il="İstanbul", rapor_klasoru=tmp_path)

    assert rapor.aday == 4
    assert rapor.sonuc == {
        "osm_camisi_bulundu:yol": 1,
        "ilce_uyusmadi": 1,
        "yalnizca_adres:yol": 1,
        "adres_bulunamadi": 1,
    }
    assert rapor.yazim == {"osm": 2, "liste": 1}

    # Adres noktasının yakınındaki, adı benzeyen OSM camisi: koordinat camiden alınır
    k1 = _konum(oturum, "Örnek Mahallesi Deneme Camii")
    assert (k1.koordinat_yontemi, k1.koordinat_durumu, k1.koordinat_guveni) == (
        "osm_eslesme",
        "dogrulanmadi",
        75,
    )
    assert _boylam(oturum, k1) == pytest.approx(29.22)
    osm = oturum.scalars(
        select(DisKaynakKaydi).where(DisKaynakKaydi.dis_kimlik == "node/101")
    ).one()
    assert osm.konum_id == k1.id
    assert (osm.normalize_veri or {})["eslesme"]["asama"] == "adres"

    # Yalnızca adres noktası: düşük güven, yayınlanamaz
    k3 = _konum(oturum, "Yalnız Camii")
    assert (k3.koordinat_yontemi, k3.koordinat_guveni) == ("geokod", 30)
    assert _boylam(oturum, k3) == pytest.approx(29.29)
    # İlçesi uyuşmayan ve bulunamayan adresler koordinatsız kalır
    assert _konum(oturum, "Birinci Deneme Camii").geom is None
    assert _konum(oturum, "Kayıp Camii").koordinat_durumu == "yok"

    # OSM yazımı önce denenir; aynı metin iki kez sorgulanmaz ("Sahil Yolu")
    assert geokod.sorgular.count(("Sahil Yolu", "Tuzla")) == 1
    assert ("Yalnız Sokağı", "Pendik") in geokod.sorgular

    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608
    assert oturum.scalar(text(sorgu)) == 0
    assert rapor.csv_dosyasi is not None and rapor.csv_dosyasi.exists()
    assert "openstreetmap.org/node/101" in rapor.csv_dosyasi.read_text(encoding="utf-8-sig")


def test_tekrar_calisinca_ayni_sonuc(oturum: Session) -> None:
    _hazirla(oturum)
    ilk = AdresKoordinatServisi(oturum, SahteGeokodlayici()).calistir(il="İstanbul")
    ikinci = AdresKoordinatServisi(oturum, SahteGeokodlayici()).calistir(il="İstanbul")

    assert ilk.sonuc == ikinci.sonuc
    assert ikinci.aday == 4  # önceki 2C sonuçları yeniden değerlendirilir
    assert _osm_bagli(oturum) == 1


def test_2b_eslesmelerine_dokunmaz(oturum: Session) -> None:
    _hazirla(oturum)
    KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")

    rapor = AdresKoordinatServisi(oturum, SahteGeokodlayici()).calistir(il="İstanbul")

    assert rapor.aday == 2  # Yalnız + Kayıp; 2B'nin bulduğu iki konum aday değil
    assert _konum(oturum, "Örnek Mahallesi Deneme Camii").koordinat_guveni == 95


def test_kullanicinin_koordinatina_dokunulmaz(oturum: Session) -> None:
    _hazirla(oturum)
    k = _konum(oturum, "Yalnız Camii")
    k.koordinat_yontemi = "kullanici_gps"
    k.koordinat_durumu = "dogrulanmadi"
    oturum.commit()

    rapor = AdresKoordinatServisi(oturum, SahteGeokodlayici()).calistir(il="İstanbul")

    oturum.refresh(k)
    assert rapor.aday == 3
    assert (k.koordinat_yontemi, k.geom) == ("kullanici_gps", None)


def test_kuru_calistirma_yazmaz(oturum: Session) -> None:
    _hazirla(oturum)
    rapor = AdresKoordinatServisi(oturum, SahteGeokodlayici()).calistir(
        il="İstanbul", kuru_calistirma=True
    )

    assert rapor.sonuc["osm_camisi_bulundu:yol"] == 1
    assert _konum(oturum, "Örnek Mahallesi Deneme Camii").geom is None
    assert _osm_bagli(oturum) == 0
