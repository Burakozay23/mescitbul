import 'package:material_ui/material_ui.dart';

/// Tasarım token'ları (görsel kaynak: docs/tasarım/konsept-c/design-tokens.json).
///
/// Ekranlarda sabit renk, boşluk veya boyut yazılmaz; buradan ya da
/// `Theme.of(context).extension<MescitTokenlari>()` üzerinden okunur.
/// Kontrast hedefleri: kritik metin ≥ 7:1, gövde ≥ 4.5:1, ikon/kenarlık ≥ 3:1.

abstract final class Renkler {
  static const birincil = Color(0xFF065F46); // beyaza karşı 7.68:1
  static const birincilUstu = Color(0xFFFFFFFF);
  static const birincilAcik = Color(0xFFECFDF5);
  static const arkaPlan = Color(0xFFF7F6F3);
  static const yuzey = Color(0xFFFFFFFF);
  static const metinBirincil = Color(0xFF1C1917); // 17.49:1
  static const metinIkincil = Color(0xFF57534E); // 7.63:1
  static const kenarlik =
      Color(0xFF78716C); // 4.80:1, yalnızca etkileşimli öğeler
  static const ayirici = Color(0xFFE7E5E4); // yalnızca süsleme
  static const basari = Color(0xFF15803D);
  static const uyari = Color(0xFFB45309);
  static const hata = Color(0xFFB91C1C);
  static const hataMetni = Color(0xFF991B1B); // 8.31:1
  static const odakHalkasi = Color(0xFF2563EB);
  static const haritaZemini = Color(0xFFECEEE8);
  static const kullaniciKonumu = Color(0xFF2563EB);
  static const kumeZemini = Color(0xFF1C1917);
}

/// Durum renkleri (rozet metni, zemini, halkası ve iğne). Her durumun ikonu ve iğne şekli de
/// farklıdır; anlam yalnızca renkle iletilmez.
abstract final class DurumRenkleri {
  static const dogrulandiMetin = Color(0xFF14532D);
  static const dogrulandiZemin = Color(0xFFF0FDF4);
  static const dogrulandiHalka = Color(0xFF15803D);

  static const inceleniyorMetin = Color(0xFF7C2D12);
  static const inceleniyorZemin = Color(0xFFFFF7ED);
  static const inceleniyorHalka = Color(0xFFC2410C);

  static const henuzDogrulanmadiMetin = Color(0xFF1F2937);
  static const henuzDogrulanmadiZemin = Color(0xFFF3F4F6);
  static const henuzDogrulanmadiHalka = Color(0xFF4B5563);

  static const onayBekliyorMetin = Color(0xFF7C2D12);
  static const onayBekliyorZemin = Color(0xFFFFFBEB);
  static const onayBekliyorHalka = Color(0xFFB45309);
}

/// Çizgi (kenarlık/kontur) kalınlıkları.
abstract final class Cizgi {
  static const ince = 1.5; // kart, rozet, çip ve giriş kenarlığı
  static const orta = 2.0; // odak ve seçili sekme
  static const kalin = 2.5; // küme konturu, yükleme göstergesi
}

abstract final class Bosluk {
  static const xxs = 2.0;
  static const xs = 4.0;
  static const s = 8.0;
  static const sm = 12.0;
  static const m = 16.0;
  static const l = 24.0;
  static const xl = 32.0;
}

abstract final class Yaricap {
  static const kart = 24.0;
  static const giris = 16.0;
  static const altPanel = 24.0;
  // Düğme, çip ve rozetler tam yuvarlak (stadium)
}

abstract final class Boyut {
  static const enKucukDokunma = 48.0;
  static const hedefArasiBosluk = 8.0;
  static const dugmeYuksekligi = 48.0;
  static const girisYuksekligi = 48.0;
  static const cipYuksekligi = 48.0;
  static const ikon = 20.0;
  static const gezinmeIkonu = 22.0;
  static const gezinmeYuksekligi = 64.0;
  static const bildirDairesi = 36.0; // alt menünün ortasındaki dolu daire
  static const rozetYuksekligi = 32.0;
  static const sayiRozeti = 24.0; // süzgeç düğmesindeki etkin sayısı
  static const buyukIkon = 48.0; // boş ekran ikonu
  static const durumIkonu = 40.0; // hata/boş durum mesajındaki ikon
  static const ilerlemeCubugu = 3.0;
  static const listeSatiri = 64.0; // arama sonucu satırı (en az)
  static const igneEtiketiGenisligi = 220.0;

  /// Mescit kartı: 1× yazıda yükseklik; yazı büyüdükçe 1×→2× arasında eklenen pay.
  static const kartYuksekligi = 188.0;
  static const kartYaziPayi = 150.0;

  /// Kart şeridinin üstündeki "1 / n" sayacı ve boşluğu.
  static const sayacAlani = 40.0;

  /// Kart şeridinde bir kartın ekran genişliğine oranı (yandaki kart görünsün).
  static const kartGenislikOrani = 0.86;
  static const igneGenisligi = 40.0;
  static const igneYuksekligi = 46.0;
  static const igneDokunmaGenisligi = 48.0;
  static const igneDokunmaYuksekligi = 52.0;
  static const kumeBalonu = 52.0;
}

abstract final class YaziOlcegi {
  static const yaziTipi = 'PlusJakartaSans';
  static const aciklama = 14.0; // anlam taşıyan en küçük metin
  static const govde = 16.0;
  static const govdeBuyuk = 18.0;
  static const baslik = 20.0;
  static const manset = 26.0;
  static const gosterge = 44.0; // vakit geri sayımı
  static const kritikAgirlik = FontWeight.w600;
}

abstract final class Golgeler {
  static const kart = [
    BoxShadow(color: Color(0x241C1917), offset: Offset(0, 6), blurRadius: 20),
  ];
  static const yuzen = [
    BoxShadow(color: Color(0x331C1917), offset: Offset(0, 4), blurRadius: 12),
  ];

  /// Haritanın üstünde yüzen düğme ve kartların Material yükseltisi.
  static const yuzenYukselti = 2.0;
}

/// Tema üzerinden erişilen token'lar; ileride koyu tema eklenirse yalnızca burası değişir.
@immutable
class MescitTokenlari extends ThemeExtension<MescitTokenlari> {
  const MescitTokenlari({
    required this.birincilAcik,
    required this.metinIkincil,
    required this.kenarlik,
    required this.ayirici,
    required this.hataMetni,
    required this.haritaZemini,
    required this.kumeZemini,
  });

  static const acik = MescitTokenlari(
    birincilAcik: Renkler.birincilAcik,
    metinIkincil: Renkler.metinIkincil,
    kenarlik: Renkler.kenarlik,
    ayirici: Renkler.ayirici,
    hataMetni: Renkler.hataMetni,
    haritaZemini: Renkler.haritaZemini,
    kumeZemini: Renkler.kumeZemini,
  );

  final Color birincilAcik;
  final Color metinIkincil;
  final Color kenarlik;
  final Color ayirici;
  final Color hataMetni;
  final Color haritaZemini;
  final Color kumeZemini;

  @override
  MescitTokenlari copyWith({
    Color? birincilAcik,
    Color? metinIkincil,
    Color? kenarlik,
    Color? ayirici,
    Color? hataMetni,
    Color? haritaZemini,
    Color? kumeZemini,
  }) {
    return MescitTokenlari(
      birincilAcik: birincilAcik ?? this.birincilAcik,
      metinIkincil: metinIkincil ?? this.metinIkincil,
      kenarlik: kenarlik ?? this.kenarlik,
      ayirici: ayirici ?? this.ayirici,
      hataMetni: hataMetni ?? this.hataMetni,
      haritaZemini: haritaZemini ?? this.haritaZemini,
      kumeZemini: kumeZemini ?? this.kumeZemini,
    );
  }

  @override
  MescitTokenlari lerp(MescitTokenlari? other, double t) {
    if (other == null) return this;
    return MescitTokenlari(
      birincilAcik: Color.lerp(birincilAcik, other.birincilAcik, t)!,
      metinIkincil: Color.lerp(metinIkincil, other.metinIkincil, t)!,
      kenarlik: Color.lerp(kenarlik, other.kenarlik, t)!,
      ayirici: Color.lerp(ayirici, other.ayirici, t)!,
      hataMetni: Color.lerp(hataMetni, other.hataMetni, t)!,
      haritaZemini: Color.lerp(haritaZemini, other.haritaZemini, t)!,
      kumeZemini: Color.lerp(kumeZemini, other.kumeZemini, t)!,
    );
  }
}

extension TokenErisimi on BuildContext {
  MescitTokenlari get tokenlar =>
      Theme.of(this).extension<MescitTokenlari>() ?? MescitTokenlari.acik;
}
