import 'package:material_ui/material_ui.dart';

import '../../../core/durum/kayit_durumu.dart';
import '../../../core/map/harita_turleri.dart';

/// Backend'in `KonumOzeti` yanıtı (bkz. backend/app/schemas/konum.py).
@immutable
class KonumOzeti {
  const KonumOzeti({
    required this.id,
    required this.ad,
    required this.ibadetYeriTuru,
    required this.tesisTuru,
    required this.ilce,
    required this.enlem,
    required this.boylam,
    this.binaAdi,
    this.mahalle,
    this.ozellikler = const [],
    this.mesafeM,
    this.dogrulandiMi = false,
  });

  factory KonumOzeti.jsondan(Map<String, dynamic> j) => KonumOzeti(
        id: j['id'] as String,
        ad: j['ad'] as String,
        ibadetYeriTuru: j['ibadet_yeri_turu'] as String,
        tesisTuru: j['tesis_turu'] as String,
        binaAdi: j['bina_adi'] as String?,
        ilce: j['ilce'] as String,
        mahalle: j['mahalle'] as String?,
        enlem: (j['enlem'] as num).toDouble(),
        boylam: (j['boylam'] as num).toDouble(),
        ozellikler: [
          for (final o in j['ozellikler'] as List<dynamic>) o as String,
        ],
        mesafeM: (j['mesafe_m'] as num?)?.toDouble(),
        dogrulandiMi: j['dogrulandi_mi'] as bool,
      );

  final String id;
  final String ad;
  final String ibadetYeriTuru; // cami | mescit
  final String tesisTuru;
  final String? binaAdi;
  final String ilce;
  final String? mahalle;
  final double enlem;
  final double boylam;
  final List<String> ozellikler;
  final double? mesafeM;

  /// Kayıt ve koordinatı doğrulandı (backend `dogrulandi_mi`).
  final bool dogrulandiMi;

  /// Açık bildirim sayısı backend'de henüz yok; eklenince yalnızca burası değişir.
  KayitDurumu get durum =>
      gorunenDurum(GuvenBilgisi(kayitDogrulandi: dogrulandiMi));
}

/// Backend'in `Bolge` yanıtı (il ya da ilçe).
@immutable
class Bolge {
  const Bolge({
    required this.tur,
    required this.id,
    required this.ad,
    this.il,
    this.sinirKutusu,
  });

  factory Bolge.jsondan(Map<String, dynamic> j) {
    final k = j['sinir_kutusu'] as Map<String, dynamic>?;
    return Bolge(
      tur: j['tur'] as String,
      id: j['id'] as String,
      ad: j['ad'] as String,
      il: j['il'] as String?,
      sinirKutusu: k == null
          ? null
          : HaritaSinirlari(
              bati: (k['bati'] as num).toDouble(),
              guney: (k['guney'] as num).toDouble(),
              dogu: (k['dogu'] as num).toDouble(),
              kuzey: (k['kuzey'] as num).toDouble(),
            ),
    );
  }

  final String tur; // il | ilce
  final String id;
  final String ad;

  /// İlçenin bağlı olduğu il; il için boş.
  final String? il;

  /// Sınır verisi yoksa boş.
  final HaritaSinirlari? sinirKutusu;
}

@immutable
class KonumListesi {
  const KonumListesi({required this.konumlar, required this.kirpildi});

  factory KonumListesi.jsondan(Map<String, dynamic> j) => KonumListesi(
        konumlar: [
          for (final k in j['konumlar'] as List<dynamic>)
            KonumOzeti.jsondan(k as Map<String, dynamic>),
        ],
        kirpildi: j['kirpildi'] as bool,
      );

  final List<KonumOzeti> konumlar;

  /// Sonuç sınırına ulaşıldı; haritada gösterilenden fazlası var.
  final bool kirpildi;
}

/// Haritanın hızlı süzgeçleri (bizim verimizdeki alanlarla).
@immutable
class HaritaSuzgeci {
  const HaritaSuzgeci({
    this.kadinlarBolumu = false,
    this.engelliGirisi = false,
    this.yalnizcaMescit = false,
  });

  final bool kadinlarBolumu;
  final bool engelliGirisi;
  final bool yalnizcaMescit;

  bool get bos => !kadinlarBolumu && !engelliGirisi && !yalnizcaMescit;

  HaritaSuzgeci copyWith({
    bool? kadinlarBolumu,
    bool? engelliGirisi,
    bool? yalnizcaMescit,
  }) =>
      HaritaSuzgeci(
        kadinlarBolumu: kadinlarBolumu ?? this.kadinlarBolumu,
        engelliGirisi: engelliGirisi ?? this.engelliGirisi,
        yalnizcaMescit: yalnizcaMescit ?? this.yalnizcaMescit,
      );

  /// Backend sorgu parametreleri (`ozellik` tekrarlanabilir).
  Map<String, dynamic> parametreler() => {
        if (yalnizcaMescit) 'tur': 'mescit',
        'ozellik': [
          if (kadinlarBolumu) 'kadinlar_bolumu',
          if (engelliGirisi) 'tekerlekli_sandalye_girisi',
        ],
      };

  @override
  bool operator ==(Object other) =>
      other is HaritaSuzgeci &&
      other.kadinlarBolumu == kadinlarBolumu &&
      other.engelliGirisi == engelliGirisi &&
      other.yalnizcaMescit == yalnizcaMescit;

  @override
  int get hashCode =>
      Object.hash(kadinlarBolumu, engelliGirisi, yalnizcaMescit);
}
