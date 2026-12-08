import pytest

from app.integrations.cami_listesi.normalize import (
    dis_kimlik_uret,
    gorunen_ad,
    ibadet_yeri_turu,
    icerik_ozeti,
    mahalle_cikar,
    normalize_et,
)
from app.integrations.temel import DogrulamaHatasi, NormalizeKayit
from tests.cami_listesi_ornekleri import ornek_kayit, ozellik_alani


@pytest.mark.parametrize(
    ("ham", "beklenen"),
    [
        ("DENEME C.", "Deneme Camii"),
        ("ÖRNEK MH.DENEME C.", "Örnek Mahallesi Deneme Camii"),
        ("ÖRNEK MH. DENEME C.", "Örnek Mahallesi Deneme Camii"),
        ("ÖRNEK MH.C.", "Örnek Mahallesi Camii"),
        ("DENEME C", "Deneme Camii"),  # sondaki noktasız C
        ("HZ.DENEMEC.", "Hz. Deneme Camii"),  # sona bitişik C.
        ("ÖRNEK SİT.C.", "Örnek Sitesi Camii"),
        ("ÖRNEK HAST.C.", "Örnek Hastanesi Camii"),
        ("ÖRNEK 2.C.", "Örnek 2. Camii"),
        ("IŞIKLI MESCİDİ", "Işıklı Mescidi"),
        ("DENEME MESCİDİ (IŞIKLAR)", "Deneme Mescidi (Işıklar)"),
        ("deneme c.", "Deneme Camii"),
        ("C", "C"),  # tek kelimelik "C" açılmaz
    ],
)
def test_gorunen_ad(ham: str, beklenen: str) -> None:
    assert gorunen_ad(ham) == beklenen


@pytest.mark.parametrize(
    ("ham", "beklenen"),
    [
        ("DENEME C.", "cami"),
        ("DENEME MESCİDİ", "mescit"),
        ("DENEME MESCİT", "mescit"),
        ("ÖRNEK 2.MESCİDİ", "mescit"),
        ("DENEME MESCİDİ 1", "mescit"),  # sondaki numara atlanır
        ("DENEME MESCİDİ (ÖRNEK)", "mescit"),  # sondaki parantez atlanır
        ("MESCİDİ ÖRNEK C.", "cami"),  # adında mescit geçen cami
        ("ÖRNEK MESCİD C.", "cami"),
    ],
)
def test_ibadet_yeri_turu(ham: str, beklenen: str) -> None:
    assert ibadet_yeri_turu(ham) == beklenen


@pytest.mark.parametrize(
    ("adres", "beklenen"),
    [
        ("Örnek Mahallesi Deneme Sokak No: 1 Pendik / İstanbul", "Örnek Mahallesi"),
        ("Örnek Bağları Mahallesi Deneme Cadde No: 61", "Örnek Bağları Mahallesi"),
        ("ÖRNEK MAHALLESİ DENEME CADDESİ", "Örnek Mahallesi"),
        ("örnek mah deneme cad no 5", "Örnek Mahallesi"),
        ("ÖRNEK MAH.DENEME CAD. NO .32", "Örnek Mahallesi"),
        ("Örnek Mah. Deneme Sok.", "Örnek Mahallesi"),
        ("Mahmutbey Cadde No: 3", None),  # "Mah" ile başlayan kelime mahalle değildir
        ("Bir İki Üç Dört Beş Mahallesi34570 Silivri", None),  # emin olunamaz, uydurulmaz
        ("Deneme Sokak No: 1", None),
    ],
)
def test_mahalle_cikar(adres: str, beklenen: str | None) -> None:
    assert mahalle_cikar(adres) == beklenen


def test_normalize_et_gecerli_kayit() -> None:
    sonuc = normalize_et(ornek_kayit(ad="ÖRNEK MH.DENEME C.", kadinlar_bolumu="Evet"))
    assert isinstance(sonuc, NormalizeKayit)
    assert sonuc.ad == "Örnek Mahallesi Deneme Camii"
    assert sonuc.ad_ham == "ÖRNEK MH.DENEME C."
    assert sonuc.ibadet_yeri_turu == "cami"
    assert sonuc.ilce_adi == "Pendik"
    assert sonuc.mahalle == "Örnek Mahallesi"
    assert len(sonuc.ozellikler) == 9
    assert sonuc.ozellikler["kadinlar_bolumu"] is True
    assert sonuc.ozellikler["tarihi_cami"] is False


def test_dis_kimlik_yazim_farklarindan_etkilenmez() -> None:
    assert dis_kimlik_uret("İstanbul", "Pendik", "DENEME C.") == dis_kimlik_uret(
        "istanbul", "PENDİK", "Deneme  c."
    )
    assert dis_kimlik_uret("İstanbul", "Pendik", "DENEME C.") != dis_kimlik_uret(
        "İstanbul", "Tuzla", "DENEME C."
    )


def test_icerik_ozeti_alan_sirasindan_bagimsiz() -> None:
    kayit = ornek_kayit()
    ters = dict(reversed(list(kayit.items())))
    assert icerik_ozeti(kayit) == icerik_ozeti(ters)
    assert icerik_ozeti(kayit) != icerik_ozeti(ornek_kayit(adres="Başka adres"))


def test_gecersiz_ozellik_degeri_hata_doner() -> None:
    kayit = ornek_kayit()
    kayit[ozellik_alani("kuran_kursu")] = "Belki"
    sonuc = normalize_et(kayit)
    assert isinstance(sonuc, DogrulamaHatasi)
    assert sonuc.sebep == "gecersiz_ozellik_degeri"
    assert sonuc.dis_kimlik is not None


def test_eksik_ad_hata_doner() -> None:
    sonuc = normalize_et(ornek_kayit(ad=""))
    assert isinstance(sonuc, DogrulamaHatasi)
    assert sonuc.sebep == "eksik_alan"
    assert sonuc.ayrinti["alanlar"] == ["ad"]
