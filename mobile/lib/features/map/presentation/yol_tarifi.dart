import 'package:url_launcher/url_launcher.dart';

import '../../../core/cografya.dart';
import '../data/konum_modelleri.dart';

/// Google Haritalar yol tarifi adresi (uygulama yüklüyse o açılır, yoksa tarayıcı).
/// Kartta hangi süre yazıyorsa tarif de o ulaşım türüyle açılır (2 km eşiği).
Uri yolTarifiAdresi(
  KonumOzeti k,
  ({double enlem, double boylam})? kullanici,
) {
  var tur = 'walking';
  if (kullanici != null) {
    final m = mesafeM(kullanici.enlem, kullanici.boylam, k.enlem, k.boylam);
    if (ulasimTuru(m) == UlasimTuru.araba) tur = 'driving';
  }
  return Uri.https('www.google.com', '/maps/dir/', {
    'api': '1',
    'destination': '${k.enlem},${k.boylam}',
    'travelmode': tur,
  });
}

/// Yol tarifini açar; açılamazsa `false` döner (çağıran kullanıcıya söyler).
Future<bool> yolTarifiAc(
  KonumOzeti k,
  ({double enlem, double boylam})? kullanici,
) =>
    launchUrl(
      yolTarifiAdresi(k, kullanici),
      mode: LaunchMode.externalApplication,
    );
