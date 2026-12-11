// Kümeleme, mesafe ve backend istemcisi (sahte HTTP bağdaştırıcısıyla).

import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/map/tesis_ikonlari.dart';
import 'package:mescitbul/core/durum/kayit_durumu.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/cografya.dart';
import 'package:mescitbul/core/map/kumeleme.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';

/// Testlerde metinler uygulamanın sözlüğünden okunur (ekranla aynı kaynak).
final _m = lookupUygulamaMetinleri(const Locale('tr'));

KumeNoktasi<int> _n(String id, double enlem, double boylam) =>
    KumeNoktasi(kimlik: id, enlem: enlem, boylam: boylam, veri: 0);

class _SahteBagdastirici implements HttpClientAdapter {
  _SahteBagdastirici(this.yanitla);

  final ResponseBody Function(RequestOptions istek) yanitla;
  RequestOptions? sonIstek;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    sonIstek = options;
    return yanitla(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody _json(Object govde, int durum) => ResponseBody.fromString(
      jsonEncode(govde),
      durum,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
      },
    );

void main() {
  group('kümeleme', () {
    test('ekranda yakın noktalar birleşir, uzaklar ayrı kalır', () {
      final noktalar = [
        _n('a', 40.9000, 29.2000),
        _n('b', 40.9001, 29.2001), // ~14 m
        _n('c', 40.9500, 29.2500), // ~7 km
      ];
      final kumeler = kumele(noktalar, 12);
      expect(kumeler.map((k) => k.uyeler.length).toList()..sort(), [1, 2]);
    });

    test('yakınlaşınca aynı noktalar ayrılır', () {
      final noktalar = [_n('a', 40.9000, 29.2000), _n('b', 40.9010, 29.2010)];
      expect(kumele(noktalar, 12), hasLength(1));
      expect(kumele(noktalar, 19), hasLength(2));
    });

    test('ekranda üst üste binecek iğneler (çapraz ~50 dp) birleşir', () {
      // Yakınlık 16'da: ~30 dp sağ, ~40 dp yukarı; iğne kutusu 48 × 54
      final noktalar = [_n('a', 41.0, 29.0), _n('b', 41.000648, 29.000644)];
      final a = ekranKonumu(41.0, 29.0, 16);
      final b = ekranKonumu(41.000648, 29.000644, 16);
      expect(
        (b - a).distance,
        greaterThan(44),
      ); // eski yarıçap ölçüsü birleştirmezdi
      expect(kumele(noktalar, 16), hasLength(1));
    });

    test('seçili nokta hiçbir kümeye girmez', () {
      final noktalar = [
        _n('a', 40.9, 29.2),
        _n('b', 40.9, 29.2),
        _n('c', 40.9, 29.2),
      ];
      final kumeler = kumele(noktalar, 10, seciliKimlik: 'b');
      expect(
        kumeler.where((k) => k.tekli && k.uyeler.first.kimlik == 'b'),
        hasLength(1),
      );
      expect(kumeler, hasLength(2));
    });
  });

  test('sözlük: tür seçimi ve hata mesajlarının kaynağı', () {
    expect(_m.turEtiketi('mescit'), 'Mescit');
    expect(_m.turEtiketi('cami'), 'Cami');
    // Uygulamanın kendi hataları sözlükten; backend'inki backend'in Türkçe metniyle
    expect(const ApiHatasi('ZAMAN_ASIMI').mesaj(_m), _m.hataZamanAsimi);
    expect(
      const ApiHatasi('ALAN_COK_BUYUK', sunucuMesaji: 'Görünen alan çok büyük.')
          .mesaj(_m),
      'Görünen alan çok büyük.',
    );
    expect(
      const ApiHatasi('BILINMEYEN', durumKodu: 502).mesaj(_m),
      'Beklenmeyen bir hata oluştu (502).',
    );
  });

  test('bölgeyi ekrana sığdıran yakınlık', () {
    // Kadıköy ilçesi (~8 × 7 km) telefonun görünen harita alanına (~390 × 400 dp)
    final z = alanaSigdir(
      bati: 29.0148,
      guney: 40.9500,
      dogu: 29.1112,
      kuzey: 41.0123,
      ekran: const Size(390, 400),
    );
    expect(z, inInclusiveRange(11.5, 12.5));
    // Daha büyük alan → daha küçük yakınlık; sınırlar içinde kalır
    final il = alanaSigdir(
      bati: 27.97,
      guney: 40.80,
      dogu: 29.96,
      kuzey: 41.58,
      ekran: const Size(390, 400),
    );
    expect(il, lessThan(z));
    expect(il, greaterThanOrEqualTo(3));
  });

  test('mesafe ve yürüme metni', () {
    expect(mesafeM(40.9, 29.2, 40.909, 29.2), closeTo(1000, 10));
    expect(mesafeMetni(347, _m), '350 m');
    expect(mesafeMetni(1234, _m), '1,2 km');
    expect(yurumeDakikasi(30), 1);
    expect(yurumeDakikasi(800), 10);
    expect(mesafeMetni(99700, _m), '99,7 km');
    expect(mesafeMetni(337400, _m), '337 km');
  });

  test('iğne ikonu tesis türünden gelir', () {
    expect(tesisIkonu('bagimsiz_cami'), Icons.mosque);
    expect(tesisIkonu('metro_istasyonu'), Icons.subway);
    expect(tesisIkonu('marmaray_istasyonu'), Icons.train);
    expect(tesisIkonu('avm'), Icons.local_mall);
    expect(tesisIkonu('diger'), Icons.mosque);
    expect(tesisIkonu('bilinmeyen_yeni_tur'), Icons.mosque);
  });

  test('2 km üstünde araba, altında yürüyüş süresi', () {
    expect(ulasimTuru(2000), UlasimTuru.yuruyus);
    expect(ulasimTuru(2001), UlasimTuru.araba);
    expect(sureDakikasi(800), 10); // yürüyerek
    expect(sureDakikasi(5000), 16); // şehir içi araba: 5 × 1,3 / 25 sa.
    // Kuş uçuşu ~290 km (İstanbul–Afyon): Google 4 sa. 55 dk. diyor; tahmin ~5 sa.
    expect(sureMetni(sureDakikasi(290000), _m), '5 sa. 6 dk.');
  });

  test('süre Google Haritalar gibi kısaltılır', () {
    expect(sureMetni(9, _m), '9 dk.');
    expect(sureMetni(60, _m), '1 sa.');
    expect(sureMetni(22 * 60 + 21, _m), '22 sa. 21 dk.');
    expect(sureMetni(68 * 60 + 10, _m), '68 sa.');
    // İstanbul → Afyon kuş uçuşu ~300 km: dakikalar yerine saat
    expect(sureMetni(yurumeDakikasi(300000), _m), '63 sa.');
  });

  group('konum deposu', () {
    test('süzgeçler sorguya yazılır ve yanıt çözülür', () async {
      final bagdastirici = _SahteBagdastirici(
        (_) => _json(
          {
            'konumlar': [
              {
                'id': 'k1',
                'ad': 'Deneme Camii',
                'ibadet_yeri_turu': 'cami',
                'tesis_turu': 'bagimsiz_cami',
                'bina_adi': null,
                'ilce': 'Pendik',
                'mahalle': null,
                'enlem': 40.9,
                'boylam': 29.2,
                'ozellikler': ['kadinlar_bolumu'],
                'mesafe_m': null,
                'dogrulandi_mi': true,
              },
            ],
            'kirpildi': false,
          },
          200,
        ),
      );
      final dio = apiIstemcisiOlustur(adres: 'http://sunucu/api/v1')
        ..httpClientAdapter = bagdastirici;

      final liste = await KonumDeposu(dio).alan(
        bati: 29.1,
        guney: 40.8,
        dogu: 29.3,
        kuzey: 41.0,
        suzgec: const HaritaSuzgeci(
          ozellikler: {'kadinlar_bolumu', 'tekerlekli_sandalye_girisi'},
        ),
      );

      expect(liste.konumlar.single.ad, 'Deneme Camii');
      expect(liste.konumlar.single.ozellikler, ['kadinlar_bolumu']);
      expect(liste.konumlar.single.durum, KayitDurumu.dogrulandi);
      final adres = bagdastirici.sonIstek!.uri.toString();
      expect(adres, contains('/konumlar/alan'));
      expect(adres, contains('ozellik=kadinlar_bolumu'));
      expect(adres, contains('ozellik=tekerlekli_sandalye_girisi'));
    });

    test('backend hatası kod ve Türkçe mesajla gelir', () async {
      final dio = apiIstemcisiOlustur(adres: 'http://sunucu/api/v1')
        ..httpClientAdapter = _SahteBagdastirici(
          (_) => _json(
            {
              'kod': 'ALAN_COK_BUYUK',
              'detail': 'Görünen alan çok büyük; lütfen yakınlaştırın.',
            },
            422,
          ),
        );
      await expectLater(
        KonumDeposu(dio).alan(bati: 28, guney: 40, dogu: 30, kuzey: 42),
        throwsA(
          isA<ApiHatasi>().having((h) => h.kod, 'kod', 'ALAN_COK_BUYUK'),
        ),
      );
    });

    test('bağlantı hatası anlaşılır mesaja çevrilir', () {
      final hata = ApiHatasi.dioHatasindan(
        DioException.connectionError(
          requestOptions: RequestOptions(path: '/konumlar/alan'),
          reason: 'baglanti reddedildi',
        ),
      );
      expect(hata.kod, 'BAGLANTI_YOK');
      expect(hata.mesaj(_m), contains('Sunucuya ulaşılamadı'));
    });
  });
}
