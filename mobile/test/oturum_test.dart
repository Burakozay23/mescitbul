// Oturumun sessiz yenilenmesi: kullanıcı kendisi çıkmadıkça giriş ekranı görmemeli.

import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/ag/kimlik_ekleyici.dart';
import 'package:mescitbul/features/oturum/data/oturum_modelleri.dart';
import 'package:mescitbul/features/oturum/oturum_denetleyici.dart';

import 'oturum_sahteleri.dart';

const _kayitli =
    SaklananOturum(yenilemeKarti: 'eski-kart', kullanici: ornekKullanici);
const _suresiDoldu = ApiHatasi('YENILEME_KARTI_GECERSIZ', durumKodu: 401);
const _agYok = ApiHatasi('BAGLANTI_YOK');

class _Kurulum {
  _Kurulum({SaklananOturum? kayit, String? sessiz, bool googleHazir = true})
      : kasa = SahteKartKasasi(kayit),
        google = SahteGoogleGirisi(sessiz: sessiz, yapilandirildi: googleHazir),
        depo = SahteKimlikDeposu();

  final SahteKartKasasi kasa;
  final SahteGoogleGirisi google;
  final SahteKimlikDeposu depo;
  late final ProviderContainer kap = ProviderContainer(
    overrides: oturumSahteleri(kasa: kasa, google: google, depo: depo),
  );

  /// Görülen tüm durumlar (misafire bir an bile düşüldü mü diye bakmak için)
  final durumlar = <OturumDurumu>[];

  OturumDenetleyici get denetleyici => kap.read(oturumSaglayici.notifier);
  OturumDurumu get durum => kap.read(oturumSaglayici);

  Future<void> baslat() async {
    kap.listen(oturumSaglayici, (_, yeni) => durumlar.add(yeni),
        fireImmediately: true,);
    await _bekle();
  }
}

Future<void> _bekle() async {
  for (var i = 0; i < 10; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

void main() {
  group('Açılış', () {
    test('Kayıtlı oturum yoksa misafir olarak açılır', () async {
      final k = _Kurulum();
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<Misafir>());
      expect(k.google.sessizSayisi, 1);
    });

    test(
        'Kayıtlı oturum varsa hemen girişli açılır ve kart arka planda yenilenir',
        () async {
      final k = _Kurulum(kayit: _kayitli);
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<GirisYapildi>());
      expect(k.durumlar.whereType<Misafir>(), isEmpty);
      expect(k.depo.yenilenenler, ['eski-kart']);
      // Yeni yenileme kartı telefona yazıldı (eskisi sunucuda artık geçersiz)
      expect(k.kasa.kayit?.yenilemeKarti, 'yenileme-1');
    });

    test('Uygulama yeniden kurulduysa Google ile sessizce girer', () async {
      final k = _Kurulum(sessiz: 'sessiz-belge');
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<GirisYapildi>());
      expect(k.depo.girisBelgeleri, ['sessiz-belge']);
    });

    test('Ağ yokken açılırsa oturum kapanmaz', () async {
      final k = _Kurulum(kayit: _kayitli);
      k.depo.yenilemeHatasi = _agYok;
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<GirisYapildi>());
      expect(k.kasa.kayit, isNotNull);
    });
  });

  group('Sessiz yenileme', () {
    test(
        'Yenileme kartı geçmezse Google ile sessizce yeniden girer; misafire düşmez',
        () async {
      final k = _Kurulum(kayit: _kayitli, sessiz: 'sessiz-belge');
      k.depo.yenilemeHatasi = _suresiDoldu;
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<GirisYapildi>());
      expect(k.durumlar.whereType<Misafir>(), isEmpty);
      expect(k.depo.girisBelgeleri, ['sessiz-belge']);
      expect(await k.denetleyici.erisimKarti(), 'erisim-1');
    });

    test('Google ile de girilemezse misafir olur ve kayıt silinir', () async {
      final k = _Kurulum(kayit: _kayitli);
      k.depo.yenilemeHatasi = _suresiDoldu;
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<Misafir>());
      expect(k.kasa.kayit, isNull);
    });

    test('Hesap kapatılmışsa misafir olur', () async {
      final k = _Kurulum(kayit: _kayitli);
      k.depo.yenilemeHatasi = const ApiHatasi('HESAP_KAPALI', durumKodu: 403);
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(k.durum, isA<Misafir>());
    });

    test('Geçerli erişim kartı varken yeniden yenilemez', () async {
      final k = _Kurulum(kayit: _kayitli);
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(await k.denetleyici.erisimKarti(), 'erisim-1');
      expect(await k.denetleyici.erisimKarti(), 'erisim-1');
      expect(k.depo.yenilenenler, hasLength(1));
    });

    test('Aynı anda gelen istekler tek bir yenileme yapar', () async {
      final k = _Kurulum(kayit: _kayitli);
      addTearDown(k.kap.dispose);
      await k.baslat();
      k.depo.gecikme = const Duration(milliseconds: 20);

      final kartlar = await Future.wait([
        k.denetleyici.erisimKarti(zorla: true),
        k.denetleyici.erisimKarti(zorla: true),
        k.denetleyici.erisimKarti(zorla: true),
      ]);

      expect(kartlar, ['erisim-2', 'erisim-2', 'erisim-2']);
      // Açılıştaki + tek ortak yenileme; her biri bir önceki kartla
      expect(k.depo.yenilenenler, ['eski-kart', 'yenileme-1']);
    });

    test('Misafirken kart istenirse null döner, sunucuya gidilmez', () async {
      final k = _Kurulum();
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(await k.denetleyici.erisimKarti(), isNull);
      expect(k.depo.yenilenenler, isEmpty);
    });
  });

  group('Giriş ve çıkış', () {
    test('Google ile giriş kartları saklar', () async {
      final k = _Kurulum();
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(await k.denetleyici.googleIleGiris(), isTrue);
      expect(k.durum, isA<GirisYapildi>());
      expect(k.depo.girisBelgeleri, ['etkilesimli-belge']);
      expect(k.kasa.kayit?.yenilemeKarti, 'yenileme-1');
    });

    test('Kullanıcı Google ekranında vazgeçerse misafir kalır', () async {
      final k = _Kurulum();
      k.google.etkilesimli = null;
      addTearDown(k.kap.dispose);
      await k.baslat();

      expect(await k.denetleyici.googleIleGiris(), isFalse);
      expect(k.durum, isA<Misafir>());
      expect(k.depo.girisBelgeleri, isEmpty);
    });

    test('Çıkış sunucuda ve Google’da oturumu kapatır, kaydı siler', () async {
      final k = _Kurulum(kayit: _kayitli);
      addTearDown(k.kap.dispose);
      await k.baslat();

      await k.denetleyici.cikisYap();

      expect(k.depo.cikislar, ['yenileme-1']);
      expect(k.google.cikisSayisi, 1);
      expect(k.kasa.kayit, isNull);
      expect(k.durum, isA<Misafir>());
    });

    test('Sunucuya ulaşılamasa da telefonda çıkış yapılır', () async {
      final k = _Kurulum(kayit: _kayitli);
      addTearDown(k.kap.dispose);
      await k.baslat();
      k.depo.cikisHatasi = _agYok;

      await k.denetleyici.cikisYap();

      expect(k.kasa.kayit, isNull);
      expect(k.durum, isA<Misafir>());
    });
  });

  group('Kart ekleyici', () {
    late _SahteAdaptor adaptor;
    late Dio dio;
    late List<bool> istenenler; // her kart isteğinde zorla değeri
    late List<String?> verilecekKartlar;

    setUp(() {
      adaptor = _SahteAdaptor();
      istenenler = [];
      verilecekKartlar = ['kart-1', 'kart-2'];
      dio = Dio(BaseOptions(baseUrl: 'http://sunucu'))
        ..httpClientAdapter = adaptor;
      dio.interceptors.add(KimlikEkleyici(dio, ({bool zorla = false}) async {
        istenenler.add(zorla);
        return zorla ? verilecekKartlar.last : verilecekKartlar.first;
      }),);
    });

    test('Yalnızca giriş gerektiren isteğe kart ekler', () async {
      adaptor.yanitlar.add(_tamam);
      adaptor.yanitlar.add(_tamam);

      await dio.get<dynamic>('/konumlar/yakin');
      await dio.get<dynamic>('/ben', options: kimlikliIstek());

      expect(adaptor.istekler[0].headers['Authorization'], isNull);
      expect(adaptor.istekler[1].headers['Authorization'], 'Bearer kart-1');
    });

    test('Kartın süresi dolduysa sessizce yeniler ve isteği bir kez tekrarlar',
        () async {
      adaptor.yanitlar.add(_hata(401, 'ERISIM_KARTI_SURESI_DOLDU'));
      adaptor.yanitlar.add(_tamam);

      final yanit = await dio.get<dynamic>('/ben', options: kimlikliIstek());

      expect(yanit.statusCode, 200);
      expect(adaptor.istekler.map((i) => i.headers['Authorization']),
          ['Bearer kart-1', 'Bearer kart-2'],);
      expect(istenenler, contains(true));
    });

    test('Tekrarda da reddedilirse döngüye girmez, hatayı iletir', () async {
      adaptor.yanitlar.add(_hata(401, 'ERISIM_KARTI_GECERSIZ'));
      adaptor.yanitlar.add(_hata(401, 'ERISIM_KARTI_GECERSIZ'));

      await expectLater(
        dio.get<dynamic>('/ben', options: kimlikliIstek()),
        throwsA(isA<DioException>()),
      );
      expect(adaptor.istekler, hasLength(2));
    });

    test('Giriş yoksa (GIRIS_GEREKLI) yenileme denenmez', () async {
      verilecekKartlar = [null, null];
      adaptor.yanitlar.add(_hata(401, 'GIRIS_GEREKLI'));

      final hata = await dio
          .get<dynamic>('/ben', options: kimlikliIstek())
          .then<Object?>((_) => null, onError: (Object h) => h);

      expect(hata, isA<DioException>());
      expect(
          ApiHatasi.dioHatasindan(hata! as DioException).kod, 'GIRIS_GEREKLI',);
      expect(adaptor.istekler, hasLength(1));
      expect(istenenler, [false]);
    });

    test('Kart alınırken ağ hatası olursa aynı hata ekrana ulaşır', () async {
      dio.interceptors
        ..clear()
        ..add(
            KimlikEkleyici(dio, ({bool zorla = false}) async => throw _agYok),);

      final hata = await dio
          .get<dynamic>('/ben', options: kimlikliIstek())
          .then<Object?>((_) => null, onError: (Object h) => h);

      expect(
          ApiHatasi.dioHatasindan(hata! as DioException).kod, 'BAGLANTI_YOK',);
      expect(adaptor.istekler, isEmpty);
    });
  });
}

ResponseBody _tamam(RequestOptions _) => ResponseBody.fromString(
      jsonEncode({'tamam': true}),
      200,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
      },
    );

ResponseBody Function(RequestOptions) _hata(int durum, String kod) =>
    (_) => ResponseBody.fromString(
          jsonEncode({'kod': kod, 'detail': 'Hata', 'status': durum}),
          durum,
          headers: {
            Headers.contentTypeHeader: ['application/problem+json'],
          },
        );

class _SahteAdaptor implements HttpClientAdapter {
  final istekler = <RequestOptions>[];
  final yanitlar = <ResponseBody Function(RequestOptions)>[];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    istekler.add(options);
    return yanitlar.removeAt(0)(options);
  }

  @override
  void close({bool force = false}) {}
}
