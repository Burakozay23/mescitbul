import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'harita_turleri.dart';
import 'providers/google_harita.dart';

/// Hangi harita sağlayıcısının kullanılacağı tek yerde seçilir (DI kaydı).
/// Testlerde sahte bir haritayla değiştirilir.
final haritaOlusturucuSaglayici =
    Provider<HaritaOlusturucu>((ref) => googleHaritaOlustur);

/// Konum izni yokken haritanın açıldığı yer. Şehir kodun başka hiçbir yerine yazılmaz;
/// ilk hedef şehir değişirse yalnızca burası değişir.
abstract final class VarsayilanHarita {
  static const merkez = HaritaNoktasi(41.0151, 28.9795);
  static const yakinlik = 12.0;

  /// Konum alındığında kullanılan yakınlık (yürüme mesafesi görünür)
  static const konumYakinligi = 15.0;

  /// Aramada seçilen mescide gidilirken kullanılan yakınlık (sokak düzeyi)
  static const aramaYakinligi = 17.0;
}
