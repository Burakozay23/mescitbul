import 'package:flutter/foundation.dart';
import 'package:google_sign_in/google_sign_in.dart';

/// Google Cloud'daki OAuth "Web uygulaması" istemcisinin kimliği. Derleme sırasında verilir:
///   flutter run --dart-define=GOOGLE_SUNUCU_ISTEMCI_KIMLIGI=....apps.googleusercontent.com
/// Gizli değildir (Google'ın verdiği belgenin kime verildiğini söyler), ama ortama göre
/// değiştiği için koda yazılmaz. Boşsa Google ile giriş kapalıdır.
const googleSunucuIstemciKimligi =
    String.fromEnvironment('GOOGLE_SUNUCU_ISTEMCI_KIMLIGI');

/// Google ile girişten dönen, kullanıcıya gösterilebilir hata.
class GoogleGirisHatasi implements Exception {
  const GoogleGirisHatasi(this.kod);

  final String kod;

  @override
  String toString() => 'GoogleGirisHatasi($kod)';
}

/// Telefondaki Google hesabından kimlik belgesi (ID token) alır. Belgeyi backend doğrular.
abstract interface class GoogleGirisi {
  bool get yapilandirildi;

  /// Ekran göstermeden: daha önce bu uygulamaya izin verilmiş hesap varsa belgesini döner.
  Future<String?> sessizBelge();

  /// Google'ın hesap seçme ekranını açar. Kullanıcı vazgeçerse null döner.
  Future<String?> belgeAl();

  /// Bir sonraki açılışta sessiz giriş yapılmasın diye Google tarafındaki seçimi unutur.
  Future<void> cikis();
}

class CihazGoogleGirisi implements GoogleGirisi {
  CihazGoogleGirisi({this.sunucuIstemciKimligi = googleSunucuIstemciKimligi});

  final String sunucuIstemciKimligi;
  Future<void>? _hazirlik;

  GoogleSignIn get _google => GoogleSignIn.instance;

  /// Paket yalnızca bir kez başlatılmalı.
  Future<void> _hazirla() =>
      _hazirlik ??= _google.initialize(serverClientId: sunucuIstemciKimligi);

  @override
  bool get yapilandirildi => sunucuIstemciKimligi.isNotEmpty;

  @override
  Future<String?> sessizBelge() async {
    if (!yapilandirildi) return null;
    try {
      await _hazirla();
      final hesap = await _google.attemptLightweightAuthentication();
      return hesap?.authentication.idToken;
    } on GoogleSignInException catch (hata) {
      // Sessiz giriş olmazsa kullanıcı misafir olarak devam eder; hata yine de kaydedilir
      debugPrint(
          'Sessiz Google girişi olmadı: ${hata.code.name} ${hata.description}',);
      return null;
    }
  }

  @override
  Future<String?> belgeAl() async {
    if (!yapilandirildi) throw const GoogleGirisHatasi('YAPILANDIRILMADI');
    await _hazirla();
    if (!_google.supportsAuthenticate()) {
      throw const GoogleGirisHatasi('DESTEKLENMIYOR');
    }
    try {
      final hesap = await _google.authenticate();
      final belge = hesap.authentication.idToken;
      if (belge == null) throw const GoogleGirisHatasi('BELGE_YOK');
      return belge;
    } on GoogleSignInException catch (hata) {
      if (hata.code == GoogleSignInExceptionCode.canceled) return null;
      debugPrint(
          'Google girişi başarısız: ${hata.code.name} ${hata.description}',);
      throw GoogleGirisHatasi(hata.code.name);
    }
  }

  @override
  Future<void> cikis() async {
    if (!yapilandirildi) return;
    await _hazirla();
    await _google.signOut();
  }
}
