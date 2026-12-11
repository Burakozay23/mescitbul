import 'package:dio/dio.dart';

/// Giriş gerektiren isteklerde kullanılır:
///   _dio.post('/oneriler', data: ..., options: kimlikliIstek())
Options kimlikliIstek([Options? secenekler]) =>
    (secenekler ?? Options()).copyWith(
      extra: {
        ...?secenekler?.extra,
        KimlikEkleyici.isaret: true,
      },
    );

typedef ErisimKartiAl = Future<String?> Function({bool zorla});

/// Giriş gerektiren isteklere erişim kartını ekler.
///
/// Sunucu kartın süresi doldu derse kartı sessizce yeniler ve isteği bir kez daha gönderir;
/// kullanıcı hiçbir şey fark etmez. Kart alınamazsa istek kartsız gider ve sunucunun
/// `GIRIS_GEREKLI` yanıtı ekrana ulaşır (ekran giriş ister).
class KimlikEkleyici extends Interceptor {
  KimlikEkleyici(this._dio, this._erisimKarti);

  static const isaret = 'kimlik_gerekli';
  static const _tekrarIsareti = 'kimlik_tekrar';
  static const _yenilenecekKodlar = {
    'ERISIM_KARTI_SURESI_DOLDU',
    'ERISIM_KARTI_GECERSIZ',
  };

  final Dio _dio;
  final ErisimKartiAl _erisimKarti;

  @override
  Future<void> onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    // Tekrar gönderilen istek zaten yeni kartı taşır; üzerine yazılmaz
    if (options.extra[isaret] != true ||
        options.extra[_tekrarIsareti] == true) {
      return handler.next(options);
    }
    try {
      final kart = await _erisimKarti();
      if (kart != null) options.headers['Authorization'] = 'Bearer $kart';
      handler.next(options);
    } on Exception catch (hata) {
      handler.reject(DioException(requestOptions: options, error: hata));
    }
  }

  @override
  Future<void> onError(
    DioException err,
    ErrorInterceptorHandler handler,
  ) async {
    final istek = err.requestOptions;
    final govde = err.response?.data;
    final kod = govde is Map ? govde['kod'] : null;
    final yenilenmeli = err.response?.statusCode == 401 &&
        istek.extra[isaret] == true &&
        istek.extra[_tekrarIsareti] != true &&
        _yenilenecekKodlar.contains(kod);
    if (!yenilenmeli) return handler.next(err);

    try {
      final kart = await _erisimKarti(zorla: true);
      if (kart == null) return handler.next(err);
      final tekrar = istek.copyWith(
        headers: {...istek.headers, 'Authorization': 'Bearer $kart'},
        extra: {...istek.extra, _tekrarIsareti: true},
      );
      handler.resolve(await _dio.fetch<dynamic>(tekrar));
    } on DioException catch (yeniHata) {
      handler.next(yeniHata);
    } on Exception {
      handler.next(err);
    }
  }
}
