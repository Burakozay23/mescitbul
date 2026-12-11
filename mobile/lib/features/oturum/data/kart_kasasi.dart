import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'oturum_modelleri.dart';

/// Oturumun telefonda saklandığı yer.
abstract interface class KartKasasi {
  Future<SaklananOturum?> oku();
  Future<void> yaz(SaklananOturum oturum);
  Future<void> sil();
}

/// Android'in anahtar kasasıyla (Keystore) şifrelenmiş depolama. Yenileme kartı düz metin
/// olarak saklansaydı, telefona erişen başka bir uygulama ya da yedek dosyası onu okuyup
/// kullanıcının adına oturum açabilirdi.
class GuvenliKartKasasi implements KartKasasi {
  GuvenliKartKasasi([FlutterSecureStorage? depo])
      : _depo = depo ?? const FlutterSecureStorage();

  final FlutterSecureStorage _depo;

  static const _yenilemeAnahtari = 'yenileme_karti';
  static const _kullaniciAnahtari = 'kullanici';

  @override
  Future<SaklananOturum?> oku() async {
    final kart = await _depo.read(key: _yenilemeAnahtari);
    final kullanici = await _depo.read(key: _kullaniciAnahtari);
    if (kart == null || kullanici == null) return null;
    return SaklananOturum(
      yenilemeKarti: kart,
      kullanici:
          Kullanici.jsondan(jsonDecode(kullanici) as Map<String, dynamic>),
    );
  }

  @override
  Future<void> yaz(SaklananOturum oturum) async {
    await _depo.write(key: _yenilemeAnahtari, value: oturum.yenilemeKarti);
    await _depo.write(
      key: _kullaniciAnahtari,
      value: jsonEncode(oturum.kullanici.jsona()),
    );
  }

  @override
  Future<void> sil() async {
    await _depo.delete(key: _yenilemeAnahtari);
    await _depo.delete(key: _kullaniciAnahtari);
  }
}
