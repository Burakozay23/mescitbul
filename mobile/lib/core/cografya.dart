import 'dart:math' as math;

import 'l10n/uygulama_metinleri.dart';
import '../core/l10n/metinler.dart';

/// İki nokta arası yaklaşık mesafe (haversine, metre).
double mesafeM(double enlem1, double boylam1, double enlem2, double boylam2) {
  const r = 6371000.0;
  final f1 = enlem1 * math.pi / 180;
  final f2 = enlem2 * math.pi / 180;
  final df = f2 - f1;
  final dl = (boylam2 - boylam1) * math.pi / 180;
  final a = math.pow(math.sin(df / 2), 2) +
      math.cos(f1) * math.cos(f2) * math.pow(math.sin(dl / 2), 2);
  return 2 * r * math.asin(math.sqrt(a));
}

/// Ortalama yürüme hızı (dakikada 80 m) ile süre.
int yurumeDakikasi(double metre) => math.max(1, (metre / 80).ceil());

/// Bu mesafenin (kuş uçuşu) üstünde süre arabayla verilir (kullanıcı kararı, 9 Aralık 2026).
const arabaEsigiM = 2000.0;

enum UlasimTuru { yuruyus, araba }

UlasimTuru ulasimTuru(double metre) =>
    metre > arabaEsigiM ? UlasimTuru.araba : UlasimTuru.yuruyus;

/// Arabayla KABA tahmin: trafik ve gerçek yol bilinmez (gerçek süre ücretli rota servisi ister).
/// Kuş uçuşu mesafe yol payıyla büyütülür; ilk 20 km şehir içi (25 km/sa, yol payı 1,3),
/// fazlası şehirlerarası (80 km/sa, yol payı 1,2). Örnek: kuş uçuşu ~290 km için 5 sa. 6 dk.;
/// Google aynı yolculuk için 4 sa. 55 dk. veriyor (9 Aralık 2026).
int arabaDakikasi(double metre) {
  final km = metre / 1000;
  final sehirIci = math.min(km, 20.0) * 1.3 / 25;
  final sehirlerarasi = math.max(km - 20, 0.0) * 1.2 / 80;
  return math.max(1, ((sehirIci + sehirlerarasi) * 60).ceil());
}

/// Ulaşım türüne göre süre (dakika).
int sureDakikasi(double metre) => switch (ulasimTuru(metre)) {
      UlasimTuru.yuruyus => yurumeDakikasi(metre),
      UlasimTuru.araba => arabaDakikasi(metre),
    };

// Mesafe ve süre biçimi Google Haritalar'ın Türkçe yazımıyla aynı (9 Aralık 2026'da
// google.com/maps?hl=tr yürüyüş tariflerinde görüldü): "650 m", "99,7 km", "337 km",
// "9 dk.", "22 sa. 21 dk.", "68 sa.".

/// "350 m", "1,2 km" (Türkçe ondalık virgül); 100 km ve üstü ondalıksız: "337 km".
String mesafeMetni(double metre, UygulamaMetinleri m) {
  if (metre < 1000) return m.mesafeMetre('${(metre / 10).round() * 10}');
  final km = metre / 1000;
  if (km >= 99.95) return m.mesafeKm('${km.round()}');
  return m.mesafeKm(km.toStringAsFixed(1).replaceAll('.', ','));
}

/// Süre: "9 dk.", "1 sa.", "22 sa. 21 dk."; bir günü aşınca yalnızca saat: "68 sa."
/// (Google uzun sürelerde dakikayı yazmıyor; tam eşiği doğrulanmadı, 24 saat seçildi.)
String sureMetni(int dakika, UygulamaMetinleri m) {
  if (dakika < 60) return m.sureDakika('$dakika');
  if (dakika >= 24 * 60) return m.sureSaat('${(dakika / 60).round()}');
  final saat = dakika ~/ 60;
  final kalan = dakika % 60;
  return kalan == 0 ? m.sureSaat('$saat') : m.sureSaatDakika('$saat', '$kalan');
}
