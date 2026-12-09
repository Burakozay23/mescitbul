import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

/// Harita sağlayıcısından bağımsız türler. Ekranlar yalnızca bunları kullanır; Google'a özgü kod
/// yalnızca `core/map/providers/` altındadır (sağlayıcı değişirse yalnızca orası değişir).

@immutable
class HaritaNoktasi {
  const HaritaNoktasi(this.enlem, this.boylam);

  final double enlem;
  final double boylam;
}

@immutable
class HaritaSinirlari {
  const HaritaSinirlari({
    required this.bati,
    required this.guney,
    required this.dogu,
    required this.kuzey,
  });

  final double bati;
  final double guney;
  final double dogu;
  final double kuzey;
}

/// Haritaya konan işaretçi: resmi (PNG) uygulama çizer, sağlayıcı yalnızca gösterir.
@immutable
class HaritaIsaretcisi {
  const HaritaIsaretcisi({
    required this.kimlik,
    required this.nokta,
    required this.resim,
    required this.boyut,
    required this.capa,
    required this.erisimEtiketi,
    this.katman = 0,
    this.onTap,
  });

  final String kimlik;
  final HaritaNoktasi nokta;
  final Uint8List resim;

  /// Mantıksal piksel (dp) cinsinden görünen boyut.
  final Size boyut;

  /// Resmin haritadaki noktaya denk gelen yeri (0–1): iğnede alt orta, kümede merkez.
  final Offset capa;
  final String erisimEtiketi;

  /// Üstte çizilme sırası (seçili iğne en üstte).
  final int katman;
  final VoidCallback? onTap;
}

abstract class HaritaDenetleyicisi {
  Future<void> git(HaritaNoktasi nokta, {double? yakinlik});
  Future<HaritaSinirlari> gorunenAlan();
  Future<double> yakinlik();
}

@immutable
class HaritaParametreleri {
  const HaritaParametreleri({
    required this.baslangic,
    required this.baslangicYakinligi,
    required this.isaretciler,
    required this.kullaniciKonumunuGoster,
    required this.dolgu,
    required this.onHazir,
    required this.onKameraDurdu,
  });

  final HaritaNoktasi baslangic;
  final double baslangicYakinligi;
  final List<HaritaIsaretcisi> isaretciler;
  final bool kullaniciKonumunuGoster;

  /// Haritanın üstünü/altını kaplayan arayüz kadar boşluk (seçili iğne bunların altında kalmasın).
  final EdgeInsets dolgu;
  final ValueChanged<HaritaDenetleyicisi> onHazir;
  final VoidCallback onKameraDurdu;
}

typedef HaritaOlusturucu = Widget Function(HaritaParametreleri parametreler);
