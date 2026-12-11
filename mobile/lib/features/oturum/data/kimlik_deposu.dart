import 'package:dio/dio.dart';

import '../../../core/ag/api_istemcisi.dart';
import 'oturum_modelleri.dart';

/// Backend'in kimlik uç noktaları (`/auth/google`, `/auth/yenile`, `/auth/cikis`).
///
/// Kendi Dio nesnesini kullanır: ana istemcideki kart ekleyici, kart yenilerken kendini
/// tekrar çağırıp döngüye girmesin.
class KimlikDeposu {
  KimlikDeposu(this._dio);

  final Dio _dio;

  Future<Kartlar> googleIleGiris(String kimlikBelgesi) => _kartlar(
        '/auth/google',
        {'kimlik_belgesi': kimlikBelgesi, 'istemci_turu': 'mobil'},
      );

  Future<Kartlar> yenile(String yenilemeKarti) =>
      _kartlar('/auth/yenile', {'yenileme_karti': yenilemeKarti});

  Future<void> cikis(String yenilemeKarti) async {
    try {
      await _dio
          .post<void>('/auth/cikis', data: {'yenileme_karti': yenilemeKarti});
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }

  Future<Kartlar> _kartlar(String yol, Map<String, dynamic> govde) async {
    try {
      final yanit = await _dio.post<Map<String, dynamic>>(yol, data: govde);
      final veri = yanit.data;
      if (veri == null) throw const ApiHatasi('BOS_YANIT');
      return Kartlar.jsondan(veri);
    } on DioException catch (hata) {
      throw ApiHatasi.dioHatasindan(hata);
    }
  }
}
