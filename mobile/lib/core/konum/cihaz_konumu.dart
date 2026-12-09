import 'package:flutter/foundation.dart' show kDebugMode;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:geolocator/geolocator.dart';

/// Konum izninin kullanıcıya anlatılacak hâli.
enum KonumIzni { verildi, reddedildi, kaliciReddedildi, servisKapali }

/// Telefonun konumu. Yalnızca uygulama açıkken kullanılır; arka plan konumu istenmez.
/// Testlerde sahte bir uygulamayla değiştirilir.
abstract class CihazKonumu {
  /// İzni kontrol eder; [iste] true ise ve izin henüz sorulmadıysa sorar.
  Future<KonumIzni> izin({bool iste = false});

  /// Şu anki konum (enlem, boylam); alınamazsa null.
  Future<({double enlem, double boylam})?> konum();

  Future<void> uygulamaAyarlariniAc();
  Future<void> konumAyarlariniAc();
}

class GeolocatorCihazKonumu implements CihazKonumu {
  @override
  Future<KonumIzni> izin({bool iste = false}) async {
    if (!await Geolocator.isLocationServiceEnabled()) {
      return KonumIzni.servisKapali;
    }
    var durum = await Geolocator.checkPermission();
    if (durum == LocationPermission.denied && iste) {
      durum = await Geolocator.requestPermission();
    }
    return switch (durum) {
      LocationPermission.whileInUse ||
      LocationPermission.always =>
        KonumIzni.verildi,
      LocationPermission.deniedForever => KonumIzni.kaliciReddedildi,
      _ => KonumIzni.reddedildi,
    };
  }

  @override
  Future<({double enlem, double boylam})?> konum() async {
    try {
      final p = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(
          accuracy: LocationAccuracy.high,
          timeLimit: Duration(seconds: 10),
        ),
      );
      return (enlem: p.latitude, boylam: p.longitude);
    } on Exception {
      // Konum alınamadı (zaman aşımı, servis kapandı): uygulama konumsuz devam eder
      final son = await Geolocator.getLastKnownPosition();
      return son == null ? null : (enlem: son.latitude, boylam: son.longitude);
    }
  }

  @override
  Future<void> uygulamaAyarlariniAc() => Geolocator.openAppSettings();

  @override
  Future<void> konumAyarlariniAc() => Geolocator.openLocationSettings();
}

/// Yalnızca geliştirme: `--dart-define=GELISTIRME_KONUMU=41.0054,28.9768` verilirse telefonun
/// gerçek konumu yerine bu nokta kullanılır (ör. İstanbul dışındayken İstanbul'u denemek için).
/// Yayın sürümünde (kDebugMode false) hiçbir etkisi yoktur.
const _gelistirmeKonumu = String.fromEnvironment('GELISTIRME_KONUMU');

final cihazKonumuSaglayici = Provider<CihazKonumu>((ref) {
  final sabit = kDebugMode ? _sabitKonumuCoz(_gelistirmeKonumu) : null;
  return sabit == null ? GeolocatorCihazKonumu() : _SabitCihazKonumu(sabit);
});

({double enlem, double boylam})? _sabitKonumuCoz(String metin) {
  final parcalar = metin.split(',');
  if (parcalar.length != 2) return null;
  final enlem = double.tryParse(parcalar[0].trim());
  final boylam = double.tryParse(parcalar[1].trim());
  return enlem == null || boylam == null
      ? null
      : (enlem: enlem, boylam: boylam);
}

class _SabitCihazKonumu implements CihazKonumu {
  _SabitCihazKonumu(this._konum);

  final ({double enlem, double boylam}) _konum;

  @override
  Future<KonumIzni> izin({bool iste = false}) async => KonumIzni.verildi;

  @override
  Future<({double enlem, double boylam})?> konum() async => _konum;

  @override
  Future<void> uygulamaAyarlariniAc() async {}

  @override
  Future<void> konumAyarlariniAc() async {}
}
