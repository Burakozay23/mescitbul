import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/ag/api_istemcisi.dart';
import 'konum_modelleri.dart';

/// Backend'in konum uç noktaları (`/konumlar/yakin`, `/konumlar/alan`, `/konumlar/ara`).
class KonumDeposu {
  KonumDeposu(this._dio);

  final Dio _dio;

  Future<KonumListesi> yakin({
    required double enlem,
    required double boylam,
    double yaricapM = 5000,
    int adet = 20,
    HaritaSuzgeci suzgec = const HaritaSuzgeci(),
    String? tesisTuru,
  }) =>
      _getir('/konumlar/yakin', {
        'enlem': enlem,
        'boylam': boylam,
        'yaricap_m': yaricapM,
        'adet': adet,
        ...suzgec.parametreler(),
        if (tesisTuru != null) 'tesis_turu': tesisTuru,
      });

  /// Ad, bina, mahalle, adres ve ilçede arar (Türkçe harften bağımsız; en az 2 harf).
  Future<KonumListesi> ara(String sorgu, {int adet = 20}) =>
      _getir('/konumlar/ara', {'q': sorgu, 'adet': adet});

  /// İl ve ilçe araması; haritayı o bölgeye götürmek için sınır kutusu döner.
  Future<List<Bolge>> bolgeler(String sorgu) async {
    try {
      final yanit = await _dio.get<List<dynamic>>(
        '/bolgeler/ara',
        queryParameters: {'q': sorgu},
      );
      return [
        for (final b in yanit.data ?? const <dynamic>[])
          Bolge.jsondan(b as Map<String, dynamic>),
      ];
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }

  Future<KonumListesi> alan({
    required double bati,
    required double guney,
    required double dogu,
    required double kuzey,
    HaritaSuzgeci suzgec = const HaritaSuzgeci(),
  }) =>
      _getir('/konumlar/alan', {
        'bati': bati,
        'guney': guney,
        'dogu': dogu,
        'kuzey': kuzey,
        ...suzgec.parametreler(),
      });

  /// Mescidin tüm ayrıntıları (adres, kat, tarif, özellik değerleri).
  Future<KonumDetayi> detay(String id) async {
    try {
      final yanit = await _dio.get<Map<String, dynamic>>('/konumlar/$id');
      final govde = yanit.data;
      if (govde == null) throw const ApiHatasi('BOS_YANIT');
      return KonumDetayi.jsondan(govde);
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }

  Future<List<TesisTuru>> tesisTurleri() async => [
        for (final o in await _liste('/tesis-turleri'))
          TesisTuru.jsondan(o as Map<String, dynamic>),
      ];

  Future<List<OzellikTanimi>> ozellikTanimlari() async => [
        for (final o in await _liste('/ozellik-tanimlari'))
          OzellikTanimi.jsondan(o as Map<String, dynamic>),
      ];

  Future<List<dynamic>> _liste(String yol) async {
    try {
      final yanit = await _dio.get<List<dynamic>>(yol);
      final govde = yanit.data;
      if (govde == null) throw const ApiHatasi('BOS_YANIT');
      return govde;
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }

  Future<KonumListesi> _getir(
    String yol,
    Map<String, dynamic> parametreler,
  ) async {
    try {
      final yanit = await _dio.get<Map<String, dynamic>>(
        yol,
        queryParameters: parametreler,
        // `ozellik=a&ozellik=b` biçimi (backend listeyi böyle bekler)
        options: Options(listFormat: ListFormat.multi),
      );
      final govde = yanit.data;
      if (govde == null) {
        throw const ApiHatasi('BOS_YANIT');
      }
      return KonumListesi.jsondan(govde);
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }
}

final konumDeposuSaglayici = Provider<KonumDeposu>(
  (ref) => KonumDeposu(ref.watch(apiIstemcisiSaglayici)),
);

/// Tesis türleri ve özellik tanımları uygulama açıkken bir kez alınır (sözlük; nadiren değişir).
final tesisTurleriSaglayici = FutureProvider<List<TesisTuru>>(
  (ref) => ref.watch(konumDeposuSaglayici).tesisTurleri(),
  retry: _yenidenDenemeYok,
);

final ozellikTanimlariSaglayici = FutureProvider<List<OzellikTanimi>>(
  (ref) => ref.watch(konumDeposuSaglayici).ozellikTanimlari(),
  retry: _yenidenDenemeYok,
);

/// Detay ekranı açıkken alınır, kapanınca bırakılır.
final konumDetayiSaglayici =
    FutureProvider.autoDispose.family<KonumDetayi, String>(
  (ref, id) => ref.watch(konumDeposuSaglayici).detay(id),
  retry: _yenidenDenemeYok,
);

/// Riverpod 3 hata alan isteği kendiliğinden yeniden dener; bu ekranlarda hata hemen
/// gösterilir ve "Tekrar dene" kullanıcıya bırakılır (sessizce bekletmeyiz).
Duration? _yenidenDenemeYok(int deneme, Object hata) => null;
