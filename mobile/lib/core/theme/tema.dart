import 'package:material_ui/material_ui.dart';

/// Tasarım tokenları. Ekranlarda sabit renk veya boşluk değeri yazılmaz; buradan okunur.
///
/// Not: Renkler geçicidir. Mobil arayüz için belirlediğin renk tonları Phase 4'te buraya
/// işlenecek (bkz. docs/architecture.md §10).
abstract final class Renkler {
  static const birincil = Color(0xFF0F766E);
}

abstract final class Bosluk {
  static const xs = 4.0;
  static const s = 8.0;
  static const m = 16.0;
  static const l = 24.0;
  static const xl = 32.0;
}

abstract final class Tema {
  static ThemeData acik() {
    final renkSemasi = ColorScheme.fromSeed(seedColor: Renkler.birincil);
    return ThemeData(
      colorScheme: renkSemasi,
      useMaterial3: true,
      visualDensity: VisualDensity.standard,
    );
  }
}
