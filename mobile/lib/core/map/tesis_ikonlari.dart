import 'package:material_ui/material_ui.dart';

/// Harita iğnesinin içindeki ikon: mescidin bulunduğu yerin türü (kullanıcı kararı,
/// 9 Aralık 2026). Doğrulama durumu iğnede ikonla değil, kartta etiketle gösterilir;
/// iğnenin şekli ve rengi yine durumdan gelir.
///
/// Anahtarlar backend'in `tesis_turleri` tablosundaki değerlerdir (GET /tesis-turleri).
IconData tesisIkonu(String tesisTuru) => switch (tesisTuru) {
      'bagimsiz_cami' => Icons.mosque,
      'metro_istasyonu' => Icons.subway,
      'marmaray_istasyonu' => Icons.train,
      'avm' => Icons.local_mall,
      'kutuphane' => Icons.local_library,
      'universite' => Icons.school,
      'hastane' => Icons.local_hospital,
      'havalimani' => Icons.local_airport,
      'otogar' => Icons.directions_bus,
      'park' => Icons.park,
      'kamu_binasi' => Icons.account_balance,
      'sosyal_tesis' => Icons.groups,
      // "diger": bir binaya bağlı olmayan mescitler de burada; cami ikonu en anlaşılır olanı
      _ => Icons.mosque,
    };
