import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:material_ui/material_ui.dart';

import '../durum/kayit_durumu.dart';
import '../theme/tema.dart';
import '../widgets/harita_ignesi.dart';

/// İğne ve küme resimlerini (PNG) çizer: harita sağlayıcısı widget değil resim ister.
/// Vitrindeki `HaritaIgnesi` ile aynı çiziciyi kullanır; görünüm tek yerden gelir.
/// Aynı resim tekrar tekrar çizilmesin diye önbellekte tutulur.
class IgneResimleri {
  IgneResimleri({required this.pikselOrani});

  final double pikselOrani;
  final _onbellek = <String, Uint8List>{};

  static Size igneBoyutu({required bool secili}) {
    final olcek = secili ? HaritaIgnesi.seciliOlcek : 1.0;
    return Size(Boyut.igneGenisligi * olcek, Boyut.igneYuksekligi * olcek);
  }

  static const kumeBoyutu = Size(Boyut.kumeBalonu, Boyut.kumeBalonu);

  /// [ikon] verilirse iğnenin içinde durum ikonu yerine o çizilir (ör. tesis türü).
  Future<Uint8List> igne(
    KayitDurumu durum, {
    required bool secili,
    IconData? ikon,
  }) {
    final simge = ikon ?? durumStili(durum).igneninIkonu;
    final anahtar = 'igne-${durum.name}-$secili-${simge.codePoint}';
    final hazir = _onbellek[anahtar];
    if (hazir != null) return Future.value(hazir);
    final stil = durumStili(durum);
    final boyut = igneBoyutu(secili: secili);
    return _ciz(anahtar, boyut, (tuval) {
      IgneCizici(
        sekil: stil.igneSekli,
        dolgu: stil.igne,
        kontur: secili
            ? Renkler.metinBirincil
            : (stil.igneKonturu ?? Renkler.yuzey),
        kesikKontur: stil.igneSekli == IgneSekli.kesikDaire,
      ).paint(tuval, boyut);
      final hiza = HaritaIgnesi.ikonHizasi(stil.igneSekli);
      final olcek = boyut.width / Boyut.igneGenisligi;
      _ikonCiz(
        tuval,
        simge,
        HaritaIgnesi.ikonBoyutu(stil.igneSekli) * olcek,
        stil.igneKonturu ?? Renkler.yuzey,
        Offset(boyut.width / 2, (hiza.y + 1) / 2 * boyut.height),
      );
    });
  }

  Future<Uint8List> kume(int sayi) {
    final metin = sayi > 99 ? '99+' : '$sayi';
    final anahtar = 'kume-$metin';
    final hazir = _onbellek[anahtar];
    if (hazir != null) return Future.value(hazir);
    const boyut = kumeBoyutu;
    return _ciz(anahtar, boyut, (tuval) {
      final merkez = boyut.center(Offset.zero);
      const kontur = 2.5;
      tuval.drawCircle(
        merkez,
        boyut.width / 2 - kontur,
        Paint()..color = Renkler.kumeZemini,
      );
      tuval.drawCircle(
        merkez,
        boyut.width / 2 - kontur,
        Paint()
          ..color = Renkler.yuzey
          ..style = PaintingStyle.stroke
          ..strokeWidth = kontur,
      );
      final yazi = TextPainter(
        text: TextSpan(
          text: metin,
          style: TextStyle(
            fontFamily: YaziOlcegi.yaziTipi,
            color: Renkler.yuzey,
            fontSize: metin.length > 2 ? 15 : YaziOlcegi.govdeBuyuk,
            fontWeight: FontWeight.w700,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      yazi.paint(tuval, merkez - Offset(yazi.width / 2, yazi.height / 2));
    });
  }

  void _ikonCiz(
    Canvas tuval,
    IconData ikon,
    double boyut,
    Color renk,
    Offset merkez,
  ) {
    final yazi = TextPainter(
      text: TextSpan(
        text: String.fromCharCode(ikon.codePoint),
        style: TextStyle(
          fontFamily: ikon.fontFamily,
          package: ikon.fontPackage,
          fontSize: boyut,
          color: renk,
        ),
      ),
      textDirection: TextDirection.ltr,
    )..layout();
    yazi.paint(tuval, merkez - Offset(yazi.width / 2, yazi.height / 2));
  }

  Future<Uint8List> _ciz(
    String anahtar,
    Size boyut,
    void Function(Canvas) cizim,
  ) async {
    // Galaxy A54'te iğneler ara sıra bozuk çizildi. Önlem olarak resim ilk kare çizildikten
    // sonra üretilir; tek başına yetmedi, asıl önlem simgelerin yeniden gönderilmemesi
    // (bkz. providers/google_harita.dart).
    await WidgetsBinding.instance.waitUntilFirstFrameRasterized;
    final kayit = ui.PictureRecorder();
    final tuval = Canvas(kayit)..scale(pikselOrani);
    cizim(tuval);
    final resim = await kayit.endRecording().toImage(
          (boyut.width * pikselOrani).ceil(),
          (boyut.height * pikselOrani).ceil(),
        );
    final veri = await resim.toByteData(format: ui.ImageByteFormat.png);
    if (veri == null) {
      throw StateError('İğne resmi oluşturulamadı: $anahtar');
    }
    final bayt = veri.buffer.asUint8List();
    resim.dispose();
    return _onbellek[anahtar] = bayt;
  }
}
