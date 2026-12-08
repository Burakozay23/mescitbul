"""İstasyon mescitleri içe aktarmanın gerçek PostGIS'e karşı testleri (uydurma sayfa, harita)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session

from app.integrations.istasyon_listesi.cozumle import FizikselIstasyon, fiziksel_istasyonlar
from app.models import DisKaynakKaydi, Konum, KonumOzellikDegeri, SenkronizasyonSorunu
from app.models.konum import HERKESE_ACIK_KOSUL
from app.services.istasyon_aktarma import IstasyonAktarmaServisi
from app.services.osm_yukleme import OsmYuklemeServisi
from tests.integration.test_osm_eslestirme import SINIRLAR
from tests.istasyon_ornekleri import OSM_ISTASYONLARI, esleme, hat_sayfalari

pytestmark = pytest.mark.entegrasyon


@pytest.fixture
def oturum(motor: Engine) -> Iterator[Session]:
    with Session(motor) as s:
        OsmYuklemeServisi(s).calistir(
            il="İstanbul", sinirlar=SINIRLAR, ibadet_yerleri={"elements": []}
        )
        yield s
    with motor.begin() as b:
        b.execute(
            text(
                "TRUNCATE senkronizasyon_sorunlari, dis_kaynak_kayitlari, "
                "senkronizasyon_calismalari, konum_ozellik_degerleri, konumlar, mahalleler CASCADE"
            )
        )
        b.execute(text("UPDATE ilceler SET sinir = NULL"))


def _istasyonlar() -> list[FizikselIstasyon]:
    return fiziksel_istasyonlar(hat_sayfalari(), esleme())


def _calistir(oturum: Session, **ek: object) -> object:
    return IstasyonAktarmaServisi(oturum).calistir(
        _istasyonlar(),
        OSM_ISTASYONLARI,
        il="İstanbul",
        **ek,  # type: ignore[arg-type]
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


def test_mescitli_istasyonlar_eklenir(oturum: Session, tmp_path: Path) -> None:
    rapor = IstasyonAktarmaServisi(oturum).calistir(
        _istasyonlar(), OSM_ISTASYONLARI, il="İstanbul", rapor_klasoru=tmp_path
    )

    assert (rapor.istasyon, rapor.mescitli, rapor.osm_istasyonu) == (6, 4, 5)
    assert rapor.sonuc == {
        "eklendi": 2,
        "alinmadi:yok": 1,
        "alinmadi:acilmamis": 1,
        "il_disi": 1,
        "osm_bulunamadi": 1,
    }

    deneme = _konum(oturum, "Deneme İstasyonu Mescidi")
    assert deneme.ibadet_yeri_turu == "mescit"
    assert deneme.kaynak == "istasyon_listesi"
    assert deneme.bina_adi == "Deneme İstasyonu (Marmaray, M1)"
    assert (deneme.kat, deneme.tarif, deneme.aciklama) == (None, None, None)  # metin alınmaz
    assert (deneme.koordinat_yontemi, deneme.koordinat_durumu, deneme.koordinat_guveni) == (
        "osm_eslesme",
        "dogrulanmadi",
        85,
    )
    assert deneme.mahalle == "Örnek Mahallesi"
    # İlk hat Marmaray → Marmaray noktası (n/2)
    assert _boylam(oturum, deneme) == pytest.approx(29.221)
    abdest = oturum.scalars(
        select(KonumOzellikDegeri).where(KonumOzellikDegeri.konum_id == deneme.id)
    ).one()
    assert abdest.deger is True

    sahil = _konum(oturum, "Sahil İstasyonu Mescidi")
    assert _boylam(oturum, sahil) == pytest.approx(29.35)  # Marmaray, metro değil

    # Konumsuz istasyonlar ham kayıt ve sorun olarak görünür kalır
    kayitlar = oturum.scalars(
        select(DisKaynakKaydi).where(DisKaynakKaydi.kaynak == "istasyon_listesi")
    )
    assert {k.dis_kimlik: k.konum_id is not None for k in kayitlar} == {
        "f-deneme": True,
        "f-sahil": True,
        "f-uzak": False,
        "f-kayip": False,
    }
    sorunlar = {s.dis_kimlik: s.sorun_turu for s in oturum.scalars(select(SenkronizasyonSorunu))}
    assert sorunlar == {"f-uzak": "dogrulama_hatasi", "f-kayip": "koordinat_yok"}

    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608
    assert oturum.scalar(text(sorgu)) == 0
    assert rapor.csv_dosyasi is not None
    assert "openstreetmap.org/node/2" in rapor.csv_dosyasi.read_text(encoding="utf-8-sig")


def test_tekrar_calisinca_cift_kayit_olmaz(oturum: Session) -> None:
    _calistir(oturum)
    rapor = IstasyonAktarmaServisi(oturum).calistir(_istasyonlar(), OSM_ISTASYONLARI, il="İstanbul")

    assert rapor.sonuc["degismedi"] == 2 and rapor.sonuc["eklendi"] == 0
    sayi = oturum.scalar(select(func.count()).select_from(Konum))
    assert sayi == 2


def test_kilitli_alan_ve_yayinlanmis_koordinat_korunur(oturum: Session) -> None:
    _calistir(oturum)
    deneme = _konum(oturum, "Deneme İstasyonu Mescidi")
    deneme.bina_adi = "Elle düzeltildi"
    deneme.kilitli_alanlar = ["bina_adi"]
    deneme.koordinat_durumu = "dogrulandi"
    oturum.commit()

    istasyonlar = _istasyonlar()
    osm = [o for o in OSM_ISTASYONLARI if o["id"] != 2]  # Marmaray noktası OSM'den silindi
    rapor = IstasyonAktarmaServisi(oturum).calistir(istasyonlar, osm, il="İstanbul")

    oturum.refresh(deneme)
    assert deneme.bina_adi == "Elle düzeltildi"
    assert _boylam(oturum, deneme) == pytest.approx(29.221)  # yayınlanmış koordinat taşınmaz
    assert rapor.sonuc["cakisma"] == 1


def test_artik_mescitli_olmayan_silinmez(oturum: Session) -> None:
    _calistir(oturum)
    istasyonlar = _istasyonlar()
    for ist in istasyonlar:
        if ist.ad == "Sahil":
            ist.mescit_durumu = "yok"
    rapor = IstasyonAktarmaServisi(oturum).calistir(istasyonlar, OSM_ISTASYONLARI, il="İstanbul")

    assert rapor.sonuc["artik_mescitli_degil"] == 1
    assert _konum(oturum, "Sahil İstasyonu Mescidi").durum == "aktif"
    kayit = oturum.scalars(
        select(DisKaynakKaydi).where(DisKaynakKaydi.dis_kimlik == "f-sahil")
    ).one()
    assert kayit.kaynakta_var_mi is False


def test_kuru_calistirma_yazmaz(oturum: Session) -> None:
    rapor = IstasyonAktarmaServisi(oturum).calistir(
        _istasyonlar(), OSM_ISTASYONLARI, il="İstanbul", kuru_calistirma=True
    )
    assert rapor.sonuc["eklendi"] == 2
    assert oturum.scalar(select(func.count()).select_from(Konum)) == 0


def test_yayin_secenegiyle_haritada_gorunur(oturum: Session) -> None:
    from app.services.koordinat_yayinlama import KoordinatYayinlamaServisi

    _calistir(oturum)
    servis = KoordinatYayinlamaServisi(oturum)
    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608

    # Seçenek verilmezse istasyon mescitleri görünmez (yalnızca koordinat yayınlanır)
    servis.yayinla(il="İstanbul", esik=65, liste_kayitlarini_dogrula=True)
    assert oturum.scalar(text(sorgu)) == 0

    rapor = servis.yayinla(
        il="İstanbul",
        esik=65,
        liste_kayitlarini_dogrula=False,
        istasyon_kayitlarini_dogrula=True,
    )
    assert rapor.dogrulanan_istasyon == 2
    assert oturum.scalar(text(sorgu)) == 2
