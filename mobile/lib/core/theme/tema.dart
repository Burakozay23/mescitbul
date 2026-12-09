import 'package:material_ui/material_ui.dart';

import 'tokenlar.dart';

export 'tokenlar.dart';

/// Uygulama teması: tüm değerler token'lardan gelir (bkz. tokenlar.dart).
///
/// Yalnızca açık tema tanımlı; tasarım paketinde koyu tema değerleri yok.
/// Yazı tipi: Plus Jakarta Sans (uygulamanın içinde, assets/fonts).
abstract final class Tema {
  static ThemeData acik() {
    final renkler = const ColorScheme.light(
      primary: Renkler.birincil,
      onPrimary: Renkler.birincilUstu,
      primaryContainer: Renkler.birincilAcik,
      onPrimaryContainer: Renkler.birincil,
      secondary: Renkler.birincil,
      onSecondary: Renkler.birincilUstu,
      surface: Renkler.yuzey,
      onSurface: Renkler.metinBirincil,
      onSurfaceVariant: Renkler.metinIkincil,
      outline: Renkler.kenarlik,
      outlineVariant: Renkler.ayirici,
      error: Renkler.hata,
      onError: Renkler.birincilUstu,
    );

    const tamYuvarlak = StadiumBorder();
    final dugmeBoyutu = WidgetStateProperty.all(
      const Size(Boyut.enKucukDokunma, Boyut.dugmeYuksekligi),
    );
    const dugmeYazisi = TextStyle(
      fontSize: YaziOlcegi.govde,
      fontWeight: YaziOlcegi.kritikAgirlik,
      height: 1.4,
    );

    return ThemeData(
      useMaterial3: true,
      fontFamily: YaziOlcegi.yaziTipi,
      colorScheme: renkler,
      scaffoldBackgroundColor: Renkler.arkaPlan,
      visualDensity: VisualDensity.standard,
      materialTapTargetSize: MaterialTapTargetSize.padded,
      extensions: const [MescitTokenlari.acik],
      textTheme: _yazilar(),
      dividerTheme:
          const DividerThemeData(color: Renkler.ayirici, thickness: 1),
      filledButtonTheme: FilledButtonThemeData(
        style: ButtonStyle(
          minimumSize: dugmeBoyutu,
          shape: WidgetStateProperty.all(tamYuvarlak),
          textStyle: WidgetStateProperty.all(dugmeYazisi),
          padding: WidgetStateProperty.all(
            const EdgeInsets.symmetric(horizontal: Bosluk.l),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: ButtonStyle(
          minimumSize: dugmeBoyutu,
          shape: WidgetStateProperty.all(tamYuvarlak),
          textStyle: WidgetStateProperty.all(dugmeYazisi),
          foregroundColor: WidgetStateProperty.all(Renkler.birincil),
          side: WidgetStateProperty.all(
            const BorderSide(color: Renkler.kenarlik, width: Cizgi.ince),
          ),
          padding: WidgetStateProperty.all(
            const EdgeInsets.symmetric(horizontal: Bosluk.l),
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: ButtonStyle(
          minimumSize: dugmeBoyutu,
          shape: WidgetStateProperty.all(tamYuvarlak),
          textStyle: WidgetStateProperty.all(dugmeYazisi),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Renkler.yuzey,
        constraints: const BoxConstraints(minHeight: Boyut.girisYuksekligi),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Yaricap.giris),
          borderSide: const BorderSide(color: Renkler.kenarlik),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Yaricap.giris),
          borderSide: const BorderSide(color: Renkler.kenarlik),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Yaricap.giris),
          borderSide:
              const BorderSide(color: Renkler.odakHalkasi, width: Cizgi.orta),
        ),
        errorStyle: const TextStyle(
          color: Renkler.hataMetni,
          fontSize: YaziOlcegi.aciklama,
        ),
      ),
      cardTheme: CardThemeData(
        color: Renkler.yuzey,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(Yaricap.kart),
        ),
      ),
      bottomSheetTheme: const BottomSheetThemeData(
        backgroundColor: Renkler.yuzey,
        showDragHandle: true,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(
            top: Radius.circular(Yaricap.altPanel),
          ),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        height: Boyut.gezinmeYuksekligi,
        backgroundColor: Renkler.yuzey,
        indicatorColor: Renkler.birincilAcik,
        // Seçili ikon açık yeşil zemin üstünde koyu yeşil (varsayılan beyaz görünmüyordu)
        iconTheme: WidgetStateProperty.resolveWith(
          (durum) => IconThemeData(
            size: Boyut.gezinmeIkonu,
            color: durum.contains(WidgetState.selected)
                ? Renkler.birincil
                : Renkler.metinIkincil,
          ),
        ),
        labelTextStyle: WidgetStateProperty.resolveWith(
          (durum) => TextStyle(
            fontSize: YaziOlcegi.aciklama,
            fontWeight: durum.contains(WidgetState.selected)
                ? FontWeight.w700
                : YaziOlcegi.kritikAgirlik,
            color: durum.contains(WidgetState.selected)
                ? Renkler.metinBirincil
                : Renkler.metinIkincil,
          ),
        ),
      ),
    );
  }

  static TextTheme _yazilar() {
    TextStyle stil(double boyut, double satir, [FontWeight? agirlik]) =>
        TextStyle(
          fontSize: boyut,
          height: satir,
          fontWeight: agirlik,
          color: Renkler.metinBirincil,
        );
    return TextTheme(
      displaySmall: stil(YaziOlcegi.gosterge, 1.0, FontWeight.w700).copyWith(
        fontFeatures: const [FontFeature.tabularFigures()],
      ),
      headlineSmall: stil(YaziOlcegi.manset, 1.2, FontWeight.w700),
      titleLarge: stil(YaziOlcegi.baslik, 1.3, FontWeight.w700),
      titleMedium: stil(YaziOlcegi.govde, 1.4, YaziOlcegi.kritikAgirlik),
      bodyLarge: stil(YaziOlcegi.govdeBuyuk, 1.45),
      bodyMedium: stil(YaziOlcegi.govde, 1.5),
      bodySmall: stil(YaziOlcegi.aciklama, 1.45).copyWith(
        color: Renkler.metinIkincil,
      ),
      labelLarge: stil(YaziOlcegi.govde, 1.4, YaziOlcegi.kritikAgirlik),
      labelMedium: stil(YaziOlcegi.aciklama, 1.45, YaziOlcegi.kritikAgirlik),
      labelSmall: stil(YaziOlcegi.aciklama, 1.45),
    );
  }
}
