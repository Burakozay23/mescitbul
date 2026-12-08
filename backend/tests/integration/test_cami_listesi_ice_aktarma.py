"""Cami listesi içe aktarma servisinin gerçek PostGIS'e karşı testleri (uydurma kayıtlarla)."""

from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import Engine, func, select, text
from sqlalchemy.orm import Session

from app.core.metin import tr_normalize
from app.integrations.temel import DisKaynakHatasi
from app.models import (
    DisKaynakKaydi,
    Konum,
    KonumOzellikDegeri,
    OzellikTanimi,
    SenkronizasyonCalismasi,
    SenkronizasyonSorunu,
)
from app.models.konum import HERKESE_ACIK_KOSUL
from app.services.ice_aktarma import CamiListesiIceAktarmaServisi
from tests.cami_listesi_ornekleri import ornek_kayit, ozellik_alani

pytestmark = pytest.mark.entegrasyon


@pytest.fixture
def oturum(motor: Engine) -> Iterator[Session]:
    with Session(motor) as s:
        yield s
    with motor.begin() as b:
        b.execute(
            text(
                "TRUNCATE senkronizasyon_sorunlari, dis_kaynak_kayitlari, "
                "senkronizasyon_calismalari, konum_ozellik_degerleri, konumlar CASCADE"
            )
        )


def _uc_kayit() -> list[dict[str, Any]]:
    return [
        ornek_kayit(ad="ÖRNEK MH.DENEME C.", kadinlar_bolumu="Evet"),
        ornek_kayit(ad="BİRİNCİ DENEME C.", ilce="Tuzla"),
        ornek_kayit(ad="İKİNCİ DENEME MESCİDİ", ilce="Eyüp"),  # alternatif ilçe adı
    ]


def _calistir(oturum: Session, kayitlar: list[dict[str, Any]], **secenek: Any) -> Any:
    return CamiListesiIceAktarmaServisi(oturum).calistir(
        kayitlar, il="İstanbul", beklenen_toplam=len(kayitlar), **secenek
    )


def _sayi(oturum: Session, model: Any) -> int:
    return int(oturum.scalar(select(func.count()).select_from(model)) or 0)


def test_ilk_calistirma_ekler_ve_haritada_gostermez(oturum: Session) -> None:
    rapor = _calistir(oturum, _uc_kayit())

    assert (rapor.eklenen, rapor.hatali, rapor.cakisan) == (3, 0, 0)
    assert rapor.tur_dagilimi == {"cami": 2, "mescit": 1}
    konumlar = {k.ad: k for k in oturum.scalars(select(Konum))}
    assert set(konumlar) == {
        "Örnek Mahallesi Deneme Camii",
        "Birinci Deneme Camii",
        "İkinci Deneme Mescidi",
    }
    k = konumlar["Örnek Mahallesi Deneme Camii"]
    assert (k.kaynak, k.koordinat_durumu, k.dogrulama_durumu) == (
        "cami_listesi",
        "yok",
        "dogrulanmadi",
    )
    assert k.mahalle == "Örnek Mahallesi"
    assert _sayi(oturum, KonumOzellikDegeri) == 27  # 3 kayıt x 9 özellik
    # Koordinatsız ve doğrulanmamış kayıtlar herkese açık sorgulara girmez
    # HERKESE_ACIK_KOSUL koddaki sabit bir koşuldur, dışarıdan gelen girdi değildir
    sorgu = f"SELECT count(*) FROM konumlar WHERE {HERKESE_ACIK_KOSUL}"  # noqa: S608
    acik = oturum.scalar(text(sorgu))
    assert acik == 0
    calisma = oturum.scalars(select(SenkronizasyonCalismasi)).one()
    assert (calisma.durum, calisma.eklenen) == ("tamamlandi", 3)


def test_ikinci_calistirma_cift_kayit_uretmez(oturum: Session) -> None:
    _calistir(oturum, _uc_kayit())
    rapor = _calistir(oturum, _uc_kayit())

    assert (rapor.eklenen, rapor.degismeyen, rapor.guncellenen) == (0, 3, 0)
    assert _sayi(oturum, Konum) == 3
    assert _sayi(oturum, DisKaynakKaydi) == 3
    assert _sayi(oturum, KonumOzellikDegeri) == 27


def test_normallestirme_kurali_degisince_kayit_guncellenir(oturum: Session) -> None:
    """Ham veri aynı kalsa da ad düzeltme kuralı değişirse yeni ad veritabanına yansır."""
    _calistir(oturum, _uc_kayit())
    k = oturum.scalars(select(Konum).where(Konum.ad == "Birinci Deneme Camii")).one()
    dk = oturum.scalars(select(DisKaynakKaydi).where(DisKaynakKaydi.konum_id == k.id)).one()
    # Eski kuralla üretilmiş gibi göster
    k.ad = "Birinci Deneme C."
    dk.normalize_veri = {**(dk.normalize_veri or {}), "ad": "Birinci Deneme C."}
    oturum.commit()

    rapor = _calistir(oturum, _uc_kayit())

    assert (rapor.guncellenen, rapor.degismeyen) == (1, 2)
    oturum.refresh(k)
    assert k.ad == "Birinci Deneme Camii"


def test_degisen_kayit_guncellenir(oturum: Session) -> None:
    _calistir(oturum, _uc_kayit())
    kayitlar = _uc_kayit()
    kayitlar[0] = ornek_kayit(
        ad="ÖRNEK MH.DENEME C.", adres="Yeni Mahallesi Başka Sokak No: 2", kadinlar_bolumu="Hayır"
    )
    rapor = _calistir(oturum, kayitlar)

    assert (rapor.guncellenen, rapor.degismeyen, rapor.eklenen) == (1, 2, 0)
    k = oturum.scalars(select(Konum).where(Konum.ad == "Örnek Mahallesi Deneme Camii")).one()
    assert k.adres == "Yeni Mahallesi Başka Sokak No: 2"
    assert k.mahalle == "Yeni Mahallesi"
    deger = oturum.scalar(
        select(KonumOzellikDegeri.deger)
        .join(OzellikTanimi)
        .where(KonumOzellikDegeri.konum_id == k.id, OzellikTanimi.anahtar == "kadinlar_bolumu")
    )
    assert deger is False


def test_kilitli_alan_ve_kullanici_dogrulamasi_ezilmez(oturum: Session) -> None:
    _calistir(oturum, _uc_kayit())
    k = oturum.scalars(select(Konum).where(Konum.ad == "Örnek Mahallesi Deneme Camii")).one()
    k.adres = "Kullanıcının düzelttiği adres"
    k.kilitli_alanlar = ["adres"]
    satir = oturum.scalars(
        select(KonumOzellikDegeri)
        .join(OzellikTanimi)
        .where(KonumOzellikDegeri.konum_id == k.id, OzellikTanimi.anahtar == "kadinlar_bolumu")
    ).one()
    satir.kaynak, satir.dogrulandi_mi = "kullanici", True
    oturum.commit()

    kayitlar = _uc_kayit()
    kayitlar[0] = ornek_kayit(
        ad="ÖRNEK MH.DENEME C.", adres="Kaynaktaki yeni adres", kadinlar_bolumu="Hayır"
    )
    rapor = _calistir(oturum, kayitlar)

    oturum.refresh(k)
    oturum.refresh(satir)
    assert k.adres == "Kullanıcının düzelttiği adres"
    assert satir.deger is True
    assert rapor.cakisan == 1
    sorun = oturum.scalars(
        select(SenkronizasyonSorunu).where(SenkronizasyonSorunu.sorun_turu == "cakisma")
    ).one()
    assert {a["alan"] for a in sorun.ayrinti["alanlar"]} == {"adres", "ozellik:kadinlar_bolumu"}


def test_kaynaktan_kaybolan_silinmez_isaretlenir(oturum: Session) -> None:
    _calistir(oturum, _uc_kayit())
    rapor = _calistir(oturum, _uc_kayit()[:2])

    assert rapor.kaybolan == 1
    assert _sayi(oturum, Konum) == 3  # silinmedi
    kayip = oturum.scalars(
        select(DisKaynakKaydi).where(DisKaynakKaydi.kaynakta_var_mi.is_(False))
    ).one()
    assert kayip.normalize_veri is not None
    assert kayip.normalize_veri["ad_ham"] == "İKİNCİ DENEME MESCİDİ"
    assert rapor.sorunlar["kaynakta_kayboldu"] == 1


def test_ilce_bazli_calistirma_kayip_isaretlemez(oturum: Session) -> None:
    _calistir(oturum, _uc_kayit())
    rapor = CamiListesiIceAktarmaServisi(oturum).calistir(
        [_uc_kayit()[0]], il="İstanbul", ilce="Pendik", beklenen_toplam=1
    )
    assert rapor.kaybolan == 0


def test_gecersiz_kayitlar_atilmaz_raporlanir(oturum: Session) -> None:
    gecersiz_ozellik = ornek_kayit(ad="ÜÇÜNCÜ DENEME C.")
    gecersiz_ozellik[ozellik_alani("kuran_kursu")] = "Belki"
    kayitlar = [
        *_uc_kayit(),
        ornek_kayit(ad="DÖRDÜNCÜ DENEME C.", ilce="Olmayanilce"),
        gecersiz_ozellik,
        ornek_kayit(ad="ÖRNEK MH.DENEME C."),  # aynı kimlik ikinci kez
    ]
    rapor = _calistir(oturum, kayitlar)

    assert (rapor.eklenen, rapor.hatali, rapor.atlanan) == (3, 2, 1)
    assert _sayi(oturum, Konum) == 3
    turler: dict[str, int] = {
        tur: adet
        for tur, adet in oturum.execute(
            select(SenkronizasyonSorunu.sorun_turu, func.count()).group_by(
                SenkronizasyonSorunu.sorun_turu
            )
        ).tuples()
    }
    assert turler == {"dogrulama_hatasi": 2, "olasi_cift": 1}
    sebepler = {
        s.ayrinti["sebep"]
        for s in oturum.scalars(
            select(SenkronizasyonSorunu).where(
                SenkronizasyonSorunu.sorun_turu == "dogrulama_hatasi"
            )
        )
    }
    assert sebepler == {"bilinmeyen_ilce", "gecersiz_ozellik_degeri"}


def test_kuru_calistirma_veritabanina_yazmaz(oturum: Session) -> None:
    rapor = _calistir(oturum, _uc_kayit(), kuru_calistirma=True)

    assert rapor.eklenen == 3
    assert rapor.calisma_id is None
    assert _sayi(oturum, Konum) == 0
    assert _sayi(oturum, SenkronizasyonCalismasi) == 0


def test_eksik_okumada_hata_ve_basarisiz_kaydi(oturum: Session) -> None:
    with pytest.raises(DisKaynakHatasi, match="uyuşmuyor"):
        CamiListesiIceAktarmaServisi(oturum).calistir(_uc_kayit(), il="İstanbul", beklenen_toplam=5)

    assert _sayi(oturum, Konum) == 0  # yarım veri yazılmadı
    calisma = oturum.scalars(select(SenkronizasyonCalismasi)).one()
    assert calisma.durum == "basarisiz"
    assert "uyuşmuyor" in calisma.parametreler["hata"]


@pytest.mark.parametrize(
    "metin",
    [
        "İSTANBUL Kadıköy",
        "IŞIK",
        "ERTUĞRULGAZİ MH.MERKEZ C.",
        "  Çekmeköy   Ümraniye  ",
        "İstanbul",
        "i̇stanbul",
        "ÂLÎ ÛMRAN",
        "Eyüpsultan",
        "Şişli Ağaçlı Göçbeyli",
    ],
)
def test_python_tr_normalize_sql_ile_ayni(motor: Engine, metin: str) -> None:
    with motor.connect() as b:
        sql = b.execute(text("SELECT tr_normalize(:m)"), {"m": metin}).scalar_one()
    assert tr_normalize(metin) == sql


def test_tum_ilce_adlari_python_ve_sql_ayni(motor: Engine) -> None:
    with motor.connect() as b:
        satirlar = b.execute(text("SELECT ad, tr_normalize(ad) FROM ilceler")).all()
    assert satirlar
    for ad, sql in satirlar:
        assert tr_normalize(ad) == sql, ad
