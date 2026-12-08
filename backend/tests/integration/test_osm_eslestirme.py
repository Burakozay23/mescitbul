"""OSM yükleme ve koordinat eşleştirmenin gerçek PostGIS'e karşı testleri.

Uydurma bir harita kullanılır: iki kare ilçe (Pendik, Tuzla) ve Pendik'in içinde iki mahalle.
"""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session

from app.models import DisKaynakKaydi, Konum, Mahalle
from app.models.konum import HERKESE_ACIK_KOSUL
from app.services.ice_aktarma import CamiListesiIceAktarmaServisi
from app.services.koordinat_eslestirme import KoordinatEslestirmeServisi
from app.services.koordinat_yayinlama import KoordinatYayinlamaServisi
from app.services.osm_yukleme import OsmYuklemeServisi
from tests.cami_listesi_ornekleri import ornek_kayit

pytestmark = pytest.mark.entegrasyon


def _kare(bati: float, guney: float, dogu: float, kuzey: float) -> list[dict[str, float]]:
    halka = [(bati, guney), (dogu, guney), (dogu, kuzey), (bati, kuzey), (bati, guney)]
    return [{"lon": x, "lat": y} for x, y in halka]


def _iliski(kimlik: int, ad: str, seviye: str, kare: list[dict[str, float]]) -> dict[str, Any]:
    return {
        "type": "relation",
        "id": kimlik,
        "tags": {"admin_level": seviye, "boundary": "administrative", "name": ad},
        "members": [{"type": "way", "ref": kimlik, "role": "outer", "geometry": kare}],
    }


SINIRLAR = {
    "elements": [
        _iliski(1, "Pendik", "6", _kare(29.20, 40.85, 29.30, 40.95)),
        _iliski(2, "Tuzla", "6", _kare(29.30, 40.85, 29.40, 40.95)),
        _iliski(11, "Örnek Mahallesi", "8", _kare(29.20, 40.85, 29.25, 40.95)),
        _iliski(12, "Deneme Mahallesi", "8", _kare(29.25, 40.85, 29.30, 40.95)),
        _iliski(13, "Kıyı Mahallesi", "8", _kare(29.30, 40.85, 29.40, 40.95)),
    ]
}


def _nokta(kimlik: int, ad: str | None, boylam: float, **etiket: str) -> dict[str, Any]:
    etiketler = {"amenity": "place_of_worship", "religion": "muslim", **etiket}
    if ad:
        etiketler["name"] = ad
    return {"type": "node", "id": kimlik, "lat": 40.90, "lon": boylam, "tags": etiketler}


IBADET_YERLERI = {
    "elements": [
        _nokta(101, "Deneme Camii", 29.22),  # Örnek Mahallesi
        _nokta(102, "Birinci Deneme Cami", 29.35),  # Tuzla / Kıyı
        _nokta(103, "Örnek Cemevi", 29.23),  # cemevi: eşleşmeye katılmaz
        _nokta(104, None, 29.24),  # adsız
        {  # bina çizimi: merkez noktası
            "type": "way",
            "id": 201,
            "center": {"lat": 40.90, "lon": 29.27},
            "tags": {"amenity": "place_of_worship", "religion": "muslim", "name": "Uzak Camii"},
        },
    ]
}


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
        ],
        il="İstanbul",
        beklenen_toplam=3,
    )
    OsmYuklemeServisi(oturum).calistir(
        il="İstanbul", sinirlar=SINIRLAR, ibadet_yerleri=IBADET_YERLERI
    )


def _konum(oturum: Session, ad: str) -> Konum:
    return oturum.scalars(select(Konum).where(Konum.ad == ad)).one()


def test_osm_yukleme_sinirlari_ve_noktalari_yazar(oturum: Session) -> None:
    _hazirla(oturum)

    mahalleler = {m.ad: m for m in oturum.scalars(select(Mahalle))}
    assert set(mahalleler) == {"Örnek Mahallesi", "Deneme Mahallesi", "Kıyı Mahallesi"}
    tuzla = oturum.execute(text("SELECT id FROM ilceler WHERE ad = 'Tuzla'")).scalar_one()
    assert mahalleler["Kıyı Mahallesi"].ilce_id == tuzla  # ilçe, geometriden bulundu

    noktalar = {
        k.dis_kimlik: k.normalize_veri or {}
        for k in oturum.scalars(select(DisKaynakKaydi).where(DisKaynakKaydi.kaynak == "osm"))
    }
    assert len(noktalar) == 5
    assert noktalar["node/101"]["mahalle_adi"] == "Örnek Mahallesi"
    assert noktalar["node/103"]["cemevi"] is True
    assert noktalar["way/201"]["enlem"] == 40.90  # bina çiziminin merkezi


def test_eslestirme_koordinat_yazar_ama_haritada_gostermez(oturum: Session, tmp_path: Path) -> None:
    _hazirla(oturum)
    rapor = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul", rapor_klasoru=tmp_path)

    assert rapor.eslesen == 2
    k1 = _konum(oturum, "Örnek Mahallesi Deneme Camii")
    assert (k1.koordinat_yontemi, k1.koordinat_durumu, k1.koordinat_guveni) == (
        "osm_eslesme",
        "dogrulanmadi",
        95,
    )
    boylam = oturum.scalar(
        select(func.ST_X(func.ST_GeomFromWKB(func.ST_AsBinary(Konum.geom)))).where(
            Konum.id == k1.id
        )
    )
    assert boylam == pytest.approx(29.22)
    k2 = _konum(oturum, "Birinci Deneme Camii")
    assert k2.koordinat_guveni == 95  # Tuzla'daki "Birinci Deneme Cami"
    # Adı hiçbir OSM noktasına benzemeyen konum koordinatsız kalır
    assert _konum(oturum, "Yalnız Camii").koordinat_durumu == "yok"
    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608
    assert oturum.scalar(text(sorgu)) == 0
    assert rapor.csv_eslesen is not None and rapor.csv_eslesen.exists()
    assert "google.com/maps" in rapor.csv_eslesen.read_text(encoding="utf-8-sig")


def test_eslestirme_tekrar_calisinca_ayni_sonucu_verir(oturum: Session) -> None:
    _hazirla(oturum)
    ilk = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")
    ikinci = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")

    assert (ilk.eslesen, ikinci.eslesen) == (2, 2)
    bagli = oturum.scalar(
        select(func.count())
        .select_from(DisKaynakKaydi)
        .where(DisKaynakKaydi.kaynak == "osm", DisKaynakKaydi.konum_id.is_not(None))
    )
    assert bagli == 2


def test_kullanicinin_koordinatina_dokunulmaz(oturum: Session) -> None:
    _hazirla(oturum)
    k = _konum(oturum, "Örnek Mahallesi Deneme Camii")
    k.koordinat_yontemi = "kullanici_gps"
    k.koordinat_durumu = "dogrulanmadi"
    oturum.commit()

    rapor = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")

    oturum.refresh(k)
    assert k.koordinat_yontemi == "kullanici_gps"
    assert k.geom is None
    assert rapor.aday_konum == 2


def _acik(oturum: Session) -> int:
    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608
    return int(oturum.scalar(text(sorgu)) or 0)


def _denetim_sayisi(oturum: Session, eylem: str) -> int:
    # denetim_kayitlari silinemez; testler önceki/sonraki farkına bakar
    return int(
        oturum.scalar(text("SELECT count(*) FROM denetim_kayitlari WHERE eylem = :e"), {"e": eylem})
        or 0
    )


def test_yayinlama_esik_ve_dogrulama(oturum: Session) -> None:
    _hazirla(oturum)
    KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")
    servis = KoordinatYayinlamaServisi(oturum)

    # Eşik eşleşmelerin (95) üstündeyse koordinat yayınlanmaz
    rapor = servis.yayinla(il="İstanbul", esik=96, liste_kayitlarini_dogrula=True)
    assert (rapor.dogrulanan_kayit, rapor.yayinlanan_koordinat) == (3, 0)
    assert _acik(oturum) == 0

    oncesi = _denetim_sayisi(oturum, "koordinat_toplu_yayinla")
    rapor = servis.yayinla(il="İstanbul", esik=95, liste_kayitlarini_dogrula=True)
    assert rapor.yayinlanan_koordinat == 2
    assert (rapor.herkese_acik_onceki, rapor.herkese_acik_sonraki) == (0, 2)
    assert _acik(oturum) == 2
    # Koordinatsız kayıt doğrulanmış olsa da haritada görünmez
    assert _konum(oturum, "Yalnız Camii").dogrulama_durumu == "dogrulandi"
    assert _denetim_sayisi(oturum, "koordinat_toplu_yayinla") == oncesi + 1


def test_yayinlanan_koordinata_yeni_eslestirme_dokunmaz(oturum: Session) -> None:
    _hazirla(oturum)
    KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")
    KoordinatYayinlamaServisi(oturum).yayinla(
        il="İstanbul", esik=65, liste_kayitlarini_dogrula=True
    )
    rapor = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")

    assert rapor.aday_konum == 1  # yalnızca koordinatsız kalan
    assert _acik(oturum) == 2


def test_yayin_geri_alinabilir_ve_kuru_calistirma_yazmaz(oturum: Session) -> None:
    _hazirla(oturum)
    KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul")
    servis = KoordinatYayinlamaServisi(oturum)

    kuru = servis.yayinla(
        il="İstanbul", esik=65, liste_kayitlarini_dogrula=True, kuru_calistirma=True
    )
    assert kuru.herkese_acik_sonraki == 2
    assert _acik(oturum) == 0  # kuru çalıştırma geri alındı

    servis.yayinla(il="İstanbul", esik=65, liste_kayitlarini_dogrula=True)
    assert _acik(oturum) == 2
    geri = servis.geri_al(il="İstanbul")
    assert geri.geri_alinan == 2
    assert _acik(oturum) == 0
    assert _konum(oturum, "Örnek Mahallesi Deneme Camii").koordinat_durumu == "dogrulanmadi"


def test_gecersiz_esik_reddedilir(oturum: Session) -> None:
    with pytest.raises(ValueError, match="0 ile 100"):
        KoordinatYayinlamaServisi(oturum).yayinla(
            il="İstanbul", esik=150, liste_kayitlarini_dogrula=False
        )


def test_kuru_calistirma_yazmaz(oturum: Session) -> None:
    _hazirla(oturum)
    rapor = KoordinatEslestirmeServisi(oturum).calistir(il="İstanbul", kuru_calistirma=True)

    assert rapor.eslesen == 2
    assert _konum(oturum, "Örnek Mahallesi Deneme Camii").geom is None
