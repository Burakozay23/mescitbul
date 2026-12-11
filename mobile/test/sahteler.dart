// Testler için sahte harita, konum ve depo (ağa ve telefona ihtiyaç duymaz).

import 'package:dio/dio.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/konum/cihaz_konumu.dart';
import 'package:mescitbul/core/map/harita_turleri.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';

class SahteDenetleyici implements HaritaDenetleyicisi {
  SahteDenetleyici({this.sinir = kucukAlan, this.yakinlikDegeri = 15});

  static const kucukAlan = HaritaSinirlari(
    bati: 29.20,
    guney: 40.89,
    dogu: 29.22,
    kuzey: 40.91,
  );

  HaritaSinirlari sinir;
  double yakinlikDegeri;
  final gidilenler = <HaritaNoktasi>[];
  final gidilenYakinliklar = <double?>[];

  /// Ekranın haritaya verdiği parametreler (testte "kamera durdu" taklidi için).
  HaritaParametreleri? parametreler;

  @override
  Future<void> git(HaritaNoktasi nokta, {double? yakinlik}) async {
    gidilenler.add(nokta);
    gidilenYakinliklar.add(yakinlik);
  }

  @override
  Future<HaritaSinirlari> gorunenAlan() async => sinir;

  @override
  Future<double> yakinlik() async => yakinlikDegeri;
}

/// Gerçek harita yerine boş bir kutu; hazır olunca denetleyiciyi verir.
HaritaOlusturucu sahteHarita(SahteDenetleyici d) {
  return (p) => _SahteHarita(p: p, d: d);
}

class _SahteHarita extends StatefulWidget {
  const _SahteHarita({required this.p, required this.d});

  final HaritaParametreleri p;
  final SahteDenetleyici d;

  @override
  State<_SahteHarita> createState() => _SahteHaritaState();
}

class _SahteHaritaState extends State<_SahteHarita> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance
        .addPostFrameCallback((_) => widget.p.onHazir(widget.d));
  }

  @override
  Widget build(BuildContext context) {
    widget.d.parametreler = widget.p;
    return const ColoredBox(color: Color(0xFFECEEE8));
  }
}

class SahteCihazKonumu implements CihazKonumu {
  SahteCihazKonumu({this.izinDurumu = KonumIzni.reddedildi, this.konumDegeri});

  KonumIzni izinDurumu;
  ({double enlem, double boylam})? konumDegeri;

  @override
  Future<KonumIzni> izin({bool iste = false}) async => izinDurumu;

  @override
  Future<({double enlem, double boylam})?> konum() async => konumDegeri;

  @override
  Future<void> konumAyarlariniAc() async {}

  @override
  Future<void> uygulamaAyarlariniAc() async {}
}

class SahteKonumDeposu extends KonumDeposu {
  SahteKonumDeposu({this.konumlar = const [], this.hata, this.kirpildi = false})
      : super(Dio());

  List<KonumOzeti> konumlar;
  ApiHatasi? hata;
  bool kirpildi;
  final istenenSuzgecler = <HaritaSuzgeci>[];

  @override
  Future<KonumListesi> alan({
    required double bati,
    required double guney,
    required double dogu,
    required double kuzey,
    HaritaSuzgeci suzgec = const HaritaSuzgeci(),
  }) async {
    istenenSuzgecler.add(suzgec);
    final h = hata;
    if (h != null) throw h;
    return KonumListesi(konumlar: konumlar, kirpildi: kirpildi);
  }

  // --- Detay ve sözlük ---
  KonumDetayi? detayYaniti;
  ApiHatasi? detayHatasi;
  final istenenDetaylar = <String>[];

  @override
  Future<KonumDetayi> detay(String id) async {
    istenenDetaylar.add(id);
    final h = detayHatasi;
    if (h != null) throw h;
    final d = detayYaniti;
    if (d == null) throw StateError('Testte detay yanıtı verilmedi');
    return d;
  }

  List<TesisTuru> tesisTuruYaniti = const [
    TesisTuru(anahtar: 'bagimsiz_cami', etiket: 'Bağımsız cami'),
    TesisTuru(anahtar: 'avm', etiket: 'Alışveriş merkezi'),
    TesisTuru(anahtar: 'metro_istasyonu', etiket: 'Metro istasyonu'),
  ];

  List<OzellikTanimi> ozellikYaniti = const [
    OzellikTanimi(
      anahtar: 'kadinlar_bolumu',
      etiket: 'Kadınlar için namaz alanı',
      filtrelenebilir: true,
    ),
    OzellikTanimi(
      anahtar: 'abdesthane',
      etiket: 'Abdesthane',
      filtrelenebilir: true,
    ),
    OzellikTanimi(
      anahtar: 'tarihi_cami',
      etiket: 'Tarihi cami',
      filtrelenebilir: false,
    ),
  ];

  @override
  Future<List<TesisTuru>> tesisTurleri() async => tesisTuruYaniti;

  @override
  Future<List<OzellikTanimi>> ozellikTanimlari() async => ozellikYaniti;

  // --- Arama ---
  List<KonumOzeti> aramaSonucu = const [];
  List<Bolge> bolgeSonucu = const [];
  bool aramaKirpildi = false;
  ApiHatasi? aramaHatasi;
  final arananlar = <String>[];
  final yakinIstekleri =
      <({double enlem, double boylam, String? tesisTuru, bool mescit})>[];

  @override
  Future<KonumListesi> ara(String sorgu, {int adet = 20}) async {
    arananlar.add(sorgu);
    final h = aramaHatasi;
    if (h != null) throw h;
    return KonumListesi(konumlar: aramaSonucu, kirpildi: aramaKirpildi);
  }

  @override
  Future<List<Bolge>> bolgeler(String sorgu) async {
    final h = aramaHatasi;
    if (h != null) throw h;
    return bolgeSonucu;
  }

  @override
  Future<KonumListesi> yakin({
    required double enlem,
    required double boylam,
    double yaricapM = 5000,
    int adet = 20,
    HaritaSuzgeci suzgec = const HaritaSuzgeci(),
    String? tesisTuru,
  }) async {
    yakinIstekleri.add(
      (
        enlem: enlem,
        boylam: boylam,
        tesisTuru: tesisTuru,
        mescit: suzgec.yalnizcaMescit,
      ),
    );
    return KonumListesi(konumlar: aramaSonucu, kirpildi: false);
  }
}

KonumOzeti ornekKonum(
  String id,
  String ad,
  double enlem,
  double boylam, {
  bool dogrulandiMi = true,
  String tesisTuru = 'bagimsiz_cami',
}) =>
    KonumOzeti(
      id: id,
      ad: ad,
      ibadetYeriTuru: 'cami',
      tesisTuru: tesisTuru,
      ilce: 'Pendik',
      enlem: enlem,
      boylam: boylam,
      dogrulandiMi: dogrulandiMi,
    );
