import 'package:flutter/foundation.dart' show setEquals;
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

/// Haritanın süzgeçleri (bizim verimizdeki alanlarla). Hızlı çipler ve filtre paneli aynı
/// nesneyi değiştirir; backend'e `tur`, `tesis_turu` ve tekrarlanabilir `ozellik` olarak gider.
@immutable
class HaritaSuzgeci {
  const HaritaSuzgeci({
    this.ozellikler = const {},
    this.tur,
    this.tesisTuru,
  });

  /// Hızlı çiplerin karşılığı olan özellik anahtarları
  static const kadinlarBolumuAnahtari = 'kadinlar_bolumu';
  static const engelliGirisiAnahtari = 'tekerlekli_sandalye_girisi';

  /// Hepsi "var" olmalı (backend kuralı).
  final Set<String> ozellikler;

  /// cami | mescit; boşsa ikisi de.
  final String? tur;

  /// `/tesis-turleri` anahtarlarından biri; boşsa hepsi.
  final String? tesisTuru;

  bool get kadinlarBolumu => ozellikler.contains(kadinlarBolumuAnahtari);
  bool get engelliGirisi => ozellikler.contains(engelliGirisiAnahtari);
  bool get yalnizcaMescit => tur == 'mescit';

  bool get bos => ozellikler.isEmpty && tur == null && tesisTuru == null;

  /// Filtreler düğmesindeki rozet: etkin seçim sayısı.
  int get etkinSayisi =>
      ozellikler.length + (tur == null ? 0 : 1) + (tesisTuru == null ? 0 : 1);

  HaritaSuzgeci ozellikle(String anahtar, {required bool secili}) =>
      HaritaSuzgeci(
        // Parantez şart: yoksa "..remove" koşulun tamamına uygulanır ve seçilen de silinir
        ozellikler: secili
            ? {...ozellikler, anahtar}
            : ({...ozellikler}..remove(anahtar)),
        tur: tur,
        tesisTuru: tesisTuru,
      );

  HaritaSuzgeci turle(String? yeni) =>
      HaritaSuzgeci(ozellikler: ozellikler, tur: yeni, tesisTuru: tesisTuru);

  HaritaSuzgeci tesisle(String? yeni) =>
      HaritaSuzgeci(ozellikler: ozellikler, tur: tur, tesisTuru: yeni);

  /// Backend sorgu parametreleri (`ozellik` tekrarlanabilir).
  Map<String, dynamic> parametreler() => {
        if (tur != null) 'tur': tur,
        if (tesisTuru != null) 'tesis_turu': tesisTuru,
        'ozellik': [...ozellikler]..sort(),
      };

  @override
  bool operator ==(Object other) =>
      other is HaritaSuzgeci &&
      setEquals(other.ozellikler, ozellikler) &&
      other.tur == tur &&
      other.tesisTuru == tesisTuru;

  @override
  int get hashCode =>
      Object.hash(Object.hashAllUnordered(ozellikler), tur, tesisTuru);
}

/// `/konumlar/{id}` yanıtındaki bir özellik değeri.
@immutable
class OzellikDegeri {
  const OzellikDegeri({
    required this.anahtar,
    required this.etiket,
    required this.veriTipi,
    required this.deger,
  });

  factory OzellikDegeri.jsondan(Map<String, dynamic> j) => OzellikDegeri(
        anahtar: j['anahtar'] as String,
        etiket: j['etiket'] as String,
        veriTipi: j['veri_tipi'] as String,
        deger: j['deger'],
      );

  final String anahtar;
  final String etiket;
  final String veriTipi; // evet_hayir | metin | tam_sayi | secim
  final Object? deger;
}

/// `/konumlar/{id}` yanıtı: özetin üstüne adres, kat, tarif ve özellik değerleri.
@immutable
class KonumDetayi {
  const KonumDetayi({
    required this.ozet,
    required this.il,
    this.adres,
    this.kat,
    this.tarif,
    this.aciklama,
    this.ozellikDegerleri = const [],
  });

  factory KonumDetayi.jsondan(Map<String, dynamic> j) => KonumDetayi(
        ozet: KonumOzeti.jsondan(j),
        il: j['il'] as String,
        adres: j['adres'] as String?,
        kat: j['kat'] as String?,
        tarif: j['tarif'] as String?,
        aciklama: j['aciklama'] as String?,
        ozellikDegerleri: [
          for (final o in j['ozellik_degerleri'] as List<dynamic>)
            OzellikDegeri.jsondan(o as Map<String, dynamic>),
        ],
      );

  final KonumOzeti ozet;
  final String il;
  final String? adres;
  final String? kat;
  final String? tarif;
  final String? aciklama;
  final List<OzellikDegeri> ozellikDegerleri;
}

/// `/tesis-turleri` öğesi.
@immutable
class TesisTuru {
  const TesisTuru({required this.anahtar, required this.etiket});

  factory TesisTuru.jsondan(Map<String, dynamic> j) => TesisTuru(
        anahtar: j['anahtar'] as String,
        etiket: j['etiket'] as String,
      );

  final String anahtar;
  final String etiket;
}

/// `/ozellik-tanimlari` öğesi.
@immutable
class OzellikTanimi {
  const OzellikTanimi({
    required this.anahtar,
    required this.etiket,
    required this.filtrelenebilir,
  });

  factory OzellikTanimi.jsondan(Map<String, dynamic> j) => OzellikTanimi(
        anahtar: j['anahtar'] as String,
        etiket: j['etiket'] as String,
        filtrelenebilir: j['filtrelenebilir_mi'] as bool,
      );

  final String anahtar;
  final String etiket;
  final bool filtrelenebilir;
}
