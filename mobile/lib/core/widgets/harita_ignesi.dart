import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../durum/kayit_durumu.dart';
import '../theme/tema.dart';
import '../../core/l10n/metinler.dart';

/// Haritadaki konum iğnesi. Durum başına farklı şekil (gri tonlamada da ayırt edilir),
/// içinde beyaz ikon, 2.5 dp beyaz kontur. Görsel 40 × 46, dokunma alanı 48 × 52.
/// Seçiliyken %18 büyür, koyu kontur alır ve adı üstünde yazılır.
class HaritaIgnesi extends StatelessWidget {
  const HaritaIgnesi({
    super.key,
    required this.durum,
    required this.erisimEtiketi,
    this.ad,
    this.secili = false,
    this.onTap,
  });

  final KayitDurumu durum;

  /// Ekran okuyucu için: '{ad}, {mesafe}, {durum}'.
  final String erisimEtiketi;

  /// Seçiliyken iğnenin üstünde gösterilen ad.
  final String? ad;
  final bool secili;
  final VoidCallback? onTap;

  static const seciliOlcek = 1.18;

  /// İkon, şeklin gövdesinin ortasına konur (40 × 46 kutuda):
  /// daire/kare/damla gövdesinin merkezi y = 20; üçgenin iç teğet çemberinin merkezi y ≈ 32.
  static Alignment ikonHizasi(IgneSekli sekil) {
    final merkezY = sekil == IgneSekli.ucgen ? 32.0 : Boyut.igneGenisligi / 2;
    return Alignment(0, 2 * merkezY / Boyut.igneYuksekligi - 1);
  }

  /// Üçgenin içine sığan alan dar olduğu için ikon küçülür.
  static double ikonBoyutu(IgneSekli sekil) =>
      sekil == IgneSekli.ucgen ? 16 : 20;

  @override
  Widget build(BuildContext context) {
    final stil = durumStili(durum);
    final olcek = secili ? seciliOlcek : 1.0;
    final igne = SizedBox(
      width: Boyut.igneGenisligi * olcek,
      height: Boyut.igneYuksekligi * olcek,
      child: CustomPaint(
        painter: IgneCizici(
          sekil: stil.igneSekli,
          dolgu: stil.igne,
          kontur: secili
              ? Renkler.metinBirincil
              : (stil.igneKonturu ?? Renkler.yuzey),
          kesikKontur: stil.igneSekli == IgneSekli.kesikDaire,
        ),
        child: Align(
          alignment: ikonHizasi(stil.igneSekli),
          child: Icon(
            stil.igneninIkonu,
            size: ikonBoyutu(stil.igneSekli) * olcek,
            color: stil.igneKonturu ?? Renkler.yuzey,
          ),
        ),
      ),
    );

    return Semantics(
      button: true,
      selected: secili,
      label: erisimEtiketi,
      onTap: onTap,
      excludeSemantics: true,
      child: GestureDetector(
        onTap: onTap,
        behavior: HitTestBehavior.opaque,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (secili && ad != null) _AdEtiketi(ad: ad!),
            ConstrainedBox(
              constraints: const BoxConstraints(
                minWidth: Boyut.igneDokunmaGenisligi,
                minHeight: Boyut.igneDokunmaYuksekligi,
              ),
              child: Center(child: igne),
            ),
          ],
        ),
      ),
    );
  }
}

class _AdEtiketi extends StatelessWidget {
  const _AdEtiketi({required this.ad});

  final String ad;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: Bosluk.xs),
      constraints: const BoxConstraints(maxWidth: Boyut.igneEtiketiGenisligi),
      padding: const EdgeInsets.symmetric(horizontal: Bosluk.sm, vertical: 6),
      decoration: BoxDecoration(
        color: Renkler.metinBirincil,
        borderRadius: BorderRadius.circular(Yaricap.giris),
      ),
      child: Text(
        ad,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          color: Renkler.yuzey,
          fontSize: YaziOlcegi.aciklama,
          fontWeight: YaziOlcegi.kritikAgirlik,
        ),
      ),
    );
  }
}

/// İğne şekillerini çizer. Harita paketine işaretçi resmi üretirken de aynı çizici kullanılır.
class IgneCizici extends CustomPainter {
  IgneCizici({
    required this.sekil,
    required this.dolgu,
    required this.kontur,
    this.kesikKontur = false,
  });

  final IgneSekli sekil;
  final Color dolgu;
  final Color kontur;
  final bool kesikKontur;

  static const konturKalinligi = 2.5;

  Path yol(Size boyut) {
    final g = boyut.width;
    final y = boyut.height;
    const k = konturKalinligi;
    switch (sekil) {
      case IgneSekli.damla:
        // Üstte daire, altta sivri uç
        final r = g / 2 - k;
        final merkez = Offset(g / 2, r + k);
        final uc = Offset(g / 2, y - k);
        final aci = math.asin(r / (uc.dy - merkez.dy));
        return Path()
          ..moveTo(uc.dx, uc.dy)
          ..arcTo(
            Rect.fromCircle(center: merkez, radius: r),
            math.pi / 2 + aci,
            2 * math.pi - 2 * aci,
            false,
          )
          ..close();
      case IgneSekli.ucgen:
        return Path()
          ..moveTo(g / 2, k)
          ..lineTo(g - k, y - k)
          ..lineTo(k, y - k)
          ..close();
      case IgneSekli.kare:
        // Kutu ve alttaki uç tek parça çizilir (kenar çizgisi kesintisiz, içte çentik yok)
        final kutu = Rect.fromLTWH(k, k, g - 2 * k, g - 2 * k);
        return Path.combine(
          PathOperation.union,
          Path()
            ..addRRect(RRect.fromRectAndRadius(kutu, const Radius.circular(8))),
          Path()
            ..moveTo(g / 2 - 7, kutu.bottom - 2)
            ..lineTo(g / 2, y - k)
            ..lineTo(g / 2 + 7, kutu.bottom - 2)
            ..close(),
        );
      case IgneSekli.kesikDaire:
        // Yalnızca daire; alttaki uç ayrıca, düz ve dolu çizilir (bkz. paint)
        final r = g / 2 - k;
        return Path()
          ..addOval(Rect.fromCircle(center: Offset(g / 2, r + k), radius: r));
    }
  }

  /// Kesik dairenin altındaki küçük uç: kesik çizgilerle parçalanmasın diye dolu üçgen.
  Path kesikDaireUcu(Size boyut) {
    final g = boyut.width;
    final y = boyut.height;
    const k = konturKalinligi;
    final daireAlti = g - k; // dairenin alt kenarı (çizginin dış yüzü)
    return Path()
      ..moveTo(g / 2 - 6, daireAlti - 1)
      ..lineTo(g / 2, y - k)
      ..lineTo(g / 2 + 6, daireAlti - 1)
      ..close();
  }

  @override
  void paint(Canvas canvas, Size size) {
    final sekilYolu = yol(size);
    canvas.drawPath(sekilYolu, Paint()..color = dolgu);
    final kalem = Paint()
      ..color = kontur
      ..style = PaintingStyle.stroke
      ..strokeWidth = konturKalinligi
      ..strokeJoin = StrokeJoin.round
      ..strokeCap = StrokeCap.round;
    if (!kesikKontur) {
      canvas.drawPath(sekilYolu, kalem);
      return;
    }
    // Çizgiler çevreye eşit dağıtılır; birleşme noktasında yarım çizgi kalmaz
    for (final metrik in sekilYolu.computeMetrics()) {
      final adet = math.max(8, (metrik.length / 9).round());
      final adim = metrik.length / adet;
      for (var i = 0; i < adet; i++) {
        canvas.drawPath(
          metrik.extractPath(i * adim, i * adim + adim * 0.55),
          kalem,
        );
      }
    }
    canvas.drawPath(kesikDaireUcu(size), Paint()..color = kontur);
  }

  @override
  bool shouldRepaint(IgneCizici eski) =>
      eski.sekil != sekil ||
      eski.dolgu != dolgu ||
      eski.kontur != kontur ||
      eski.kesikKontur != kesikKontur;
}

/// Ekranda birbirine çok yakın iğneleri birleştiren sayılı daire.
class KumeBalonu extends StatelessWidget {
  const KumeBalonu({super.key, required this.sayi, this.onTap});

  final int sayi;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: context.metinler.kumeErisim('$sayi'),
      onTap: onTap,
      excludeSemantics: true,
      child: GestureDetector(
        onTap: onTap,
        child: Container(
          width: Boyut.kumeBalonu,
          height: Boyut.kumeBalonu,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: context.tokenlar.kumeZemini,
            shape: BoxShape.circle,
            border: Border.all(color: Renkler.yuzey, width: Cizgi.kalin),
            boxShadow: Golgeler.yuzen,
          ),
          child: FittedBox(
            child: Padding(
              padding: const EdgeInsets.all(Bosluk.xs),
              child: Text(
                '$sayi',
                style: const TextStyle(
                  color: Renkler.yuzey,
                  fontSize: YaziOlcegi.govdeBuyuk,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
