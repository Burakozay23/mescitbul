import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../theme/tokenlar.dart';

/// Ekranda birbirine çok yakın iğneleri sayılı tek daireye birleştirir.
///
/// Uzaklık, haritanın o anki yakınlığında ekran pikseli (dp) cinsinden ölçülür (Web Mercator;
/// Google haritası 256 dp'lik karolar kullanır). İki iğne, ekranda birbirinin kutusuna girecek
/// kadar yakınsa (yatayda < kutu genişliği VE dikeyde < kutu yüksekliği) birleşir; böylece iğneler
/// üst üste binmez. Seçili iğne hiçbir kümeye girmez.

@immutable
class KumeNoktasi<T> {
  const KumeNoktasi({
    required this.kimlik,
    required this.enlem,
    required this.boylam,
    required this.veri,
  });

  final String kimlik;
  final double enlem;
  final double boylam;
  final T veri;
}

@immutable
class Kume<T> {
  const Kume(this.uyeler);

  final List<KumeNoktasi<T>> uyeler;

  bool get tekli => uyeler.length == 1;
  double get enlem =>
      uyeler.map((u) => u.enlem).reduce((a, b) => a + b) / uyeler.length;
  double get boylam =>
      uyeler.map((u) => u.boylam).reduce((a, b) => a + b) / uyeler.length;
}

Offset ekranKonumu(double enlem, double boylam, double yakinlik) {
  final dunya = 256 * math.pow(2, yakinlik);
  final x = (boylam + 180) / 360 * dunya;
  final s = math.sin(enlem.clamp(-85.0, 85.0) * math.pi / 180);
  final y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * dunya;
  return Offset(x, y);
}

List<Kume<T>> kumele<T>(
  List<KumeNoktasi<T>> noktalar,
  double yakinlik, {
  Size cakismaKutusu = const Size(
    Boyut.igneGenisligi + Boyut.hedefArasiBosluk,
    Boyut.igneYuksekligi + Boyut.hedefArasiBosluk,
  ),
  String? seciliKimlik,
}) {
  final konumlar = {
    for (final n in noktalar)
      n.kimlik: ekranKonumu(n.enlem, n.boylam, yakinlik),
  };
  final atanmis = <String>{};
  final kumeler = <Kume<T>>[];
  for (final n in noktalar) {
    if (atanmis.contains(n.kimlik)) continue;
    atanmis.add(n.kimlik);
    if (n.kimlik == seciliKimlik) {
      kumeler.add(Kume([n]));
      continue;
    }
    final uyeler = [n];
    final merkez = konumlar[n.kimlik]!;
    for (final m in noktalar) {
      if (atanmis.contains(m.kimlik) || m.kimlik == seciliKimlik) continue;
      final fark = konumlar[m.kimlik]! - merkez;
      if (fark.dx.abs() < cakismaKutusu.width &&
          fark.dy.abs() < cakismaKutusu.height) {
        uyeler.add(m);
        atanmis.add(m.kimlik);
      }
    }
    kumeler.add(Kume(uyeler));
  }
  return kumeler;
}

/// Verilen alanın, [ekran] boyutundaki (dp) haritaya kenarlarda [kenar] boşlukla sığdığı
/// yakınlık. Hesap bizde yapılır: haritanın kendi "sığdır" komutu, harita o an yeniden
/// yerleşirken (ör. üstteki arama ekranı kapanırken) yanlış boyutla çalışıp çok
/// uzaklaşabiliyor (Galaxy A54'te görüldü).
double alanaSigdir({
  required double bati,
  required double guney,
  required double dogu,
  required double kuzey,
  required Size ekran,
  double kenar = 24,
}) {
  final sol = ekranKonumu(kuzey, bati, 0);
  final sag = ekranKonumu(guney, dogu, 0);
  final genislik = math.max((sag.dx - sol.dx).abs(), 1e-9);
  final yukseklik = math.max((sag.dy - sol.dy).abs(), 1e-9);
  final w = math.max(ekran.width - 2 * kenar, 1.0);
  final h = math.max(ekran.height - 2 * kenar, 1.0);
  final olcek = math.min(w / genislik, h / yukseklik);
  return (math.log(olcek) / math.ln2).clamp(3.0, 18.0);
}
