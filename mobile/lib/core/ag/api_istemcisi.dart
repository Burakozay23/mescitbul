import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../l10n/uygulama_metinleri.dart';
import '../../core/l10n/metinler.dart';

/// Backend adresi derleme sırasında verilir:
///   flutter run --dart-define=API_ADRESI=https://.../api/v1
/// Verilmezse geliştirme adresi kullanılır: telefon USB ile bağlıyken
/// `adb reverse tcp:8000 tcp:8000` sayesinde 127.0.0.1 bilgisayardaki backend'e gider.
const apiAdresi = String.fromEnvironment(
  'API_ADRESI',
  defaultValue: 'http://127.0.0.1:8000/api/v1',
);

/// Backend'den ya da ağdan gelen, kullanıcıya gösterilebilir hata.
class ApiHatasi implements Exception {
  const ApiHatasi(this.kod, {this.sunucuMesaji, this.durumKodu});

  /// Makine için kod: backend'in `kod` alanı ya da BAGLANTI_YOK / ZAMAN_ASIMI /
  /// BOS_YANIT / BILINMEYEN.
  final String kod;

  /// Backend'in Türkçe `detail` alanı (yalnızca backend hatalarında).
  final String? sunucuMesaji;

  /// HTTP durum kodu (biliniyorsa).
  final int? durumKodu;

  /// Kullanıcıya gösterilecek açıklama: backend'inki ya da sözlükteki.
  String mesaj(UygulamaMetinleri m) => switch (kod) {
        'ZAMAN_ASIMI' => m.hataZamanAsimi,
        'BAGLANTI_YOK' => m.hataBaglantiYok,
        'BOS_YANIT' => m.hataBosYanit,
        _ =>
          sunucuMesaji ?? m.hataBilinmeyen(durumKodu?.toString() ?? m.yanitYok),
      };

  @override
  String toString() => 'ApiHatasi($kod, $durumKodu): ${sunucuMesaji ?? ''}';

  /// Dio hatasını kullanıcıya gösterilebilir hataya çevirir. Backend RFC 9457 biçiminde
  /// (`kod` + `detail`) yanıt verir; ağ hatalarında Türkçe genel bir mesaj kullanılır.
  factory ApiHatasi.dioHatasindan(DioException hata) {
    final govde = hata.response?.data;
    if (govde is Map && govde['kod'] is String && govde['detail'] is String) {
      return ApiHatasi(
        govde['kod'] as String,
        sunucuMesaji: govde['detail'] as String,
        durumKodu: hata.response?.statusCode,
      );
    }
    return switch (hata.type) {
      DioExceptionType.connectionTimeout ||
      DioExceptionType.receiveTimeout ||
      DioExceptionType.sendTimeout =>
        const ApiHatasi('ZAMAN_ASIMI'),
      DioExceptionType.connectionError => const ApiHatasi('BAGLANTI_YOK'),
      _ => ApiHatasi(
          'BILINMEYEN',
          durumKodu: hata.response?.statusCode,
        ),
    };
  }
}

Dio apiIstemcisiOlustur({String adres = apiAdresi}) {
  return Dio(
    BaseOptions(
      baseUrl: adres,
      connectTimeout: const Duration(seconds: 8),
      receiveTimeout: const Duration(seconds: 15),
      responseType: ResponseType.json,
      headers: {'Accept': 'application/json'},
    ),
  );
}

final apiIstemcisiSaglayici = Provider<Dio>((ref) {
  final dio = apiIstemcisiOlustur();
  ref.onDispose(dio.close);
  return dio;
});
