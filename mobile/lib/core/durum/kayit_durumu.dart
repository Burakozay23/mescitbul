import 'package:material_ui/material_ui.dart';

import '../l10n/uygulama_metinleri.dart';
import '../theme/tokenlar.dart';
import '../../core/l10n/metinler.dart';

/// Bir konumun kullanıcıya gösterilen güven durumu (her durumun tek etiketi var).
///
/// Görsel dil Konsept C'den (renk, ikon, iğne şekli), kurallar ve veriler bizim modelimizden gelir:
/// - Onaylanmamış öneri herkese açık haritada asla görünmez (kural 9). [onayBekliyor] yalnızca
///   öneriyi gönderen kişinin kendi katkılarında kullanılır.
/// - [dogrulandi]: kayıt ve koordinatı doğrulandı. Toplu eklenen kayıtlarda bu, koordinatın
///   harita verisiyle eşleştirilip yayın eşiğini geçmesi demektir (kullanıcı kararı, 9 Aralık
///   2026). Yerinde doğrulama (GPS kontrolünü geçen konum + fotoğraf) da yönetici onayı
///   beklemeden bu duruma getirir (8 Aralık 2026); yeni mescit önerileri ise onay bekler.
/// - Doğrulanmamış bir kayıt gösterilirse [henuzDogrulanmadi] görünür; kaynağın adı
///   kullanıcıya gösterilmez.
/// - Hiçbir durum yalnızca renkle iletilmez: her durumun ikonu, Türkçe etiketi ve iğne şekli farklıdır.
enum KayitDurumu { dogrulandi, inceleniyor, henuzDogrulanmadi, onayBekliyor }

enum IgneSekli { damla, kesikDaire, ucgen, kare }

enum DogrulamaYontemi { kullaniciGpsFotograf, yoneticiZiyareti }

extension DogrulamaYontemiMetni on DogrulamaYontemi {
  String metin(UygulamaMetinleri m) => switch (this) {
        DogrulamaYontemi.kullaniciGpsFotograf => m.yontemGpsFotograf,
        DogrulamaYontemi.yoneticiZiyareti => m.yontemSahaZiyareti,
      };
}

/// Durumu belirleyen, bizim verimizden gelen bilgiler.
@immutable
class GuvenBilgisi {
  const GuvenBilgisi({
    this.dogrulamaZamani,
    this.dogrulamaYontemi,
    this.acikRaporSayisi = 0,
    this.kendiOnerimBekliyor = false,
    this.kayitDogrulandi = false,
  });

  /// Backend'in `dogrulandi_mi` alanı: kayıt ve koordinatı doğrulandı.
  final bool kayitDogrulandi;

  /// Son yerinde doğrulama zamanı; yoksa null.
  final DateTime? dogrulamaZamani;
  final DogrulamaYontemi? dogrulamaYontemi;

  /// Henüz sonuçlanmamış hata bildirimi sayısı.
  final int acikRaporSayisi;

  /// Yalnızca kullanıcının kendi önerisi gösterilirken true olabilir.
  final bool kendiOnerimBekliyor;
}

/// Kartta ve iğnede tek durum gösterilir.
/// Öncelik: bekleyen öneri > açık bildirim > doğrulandı > henüz doğrulanmadı.
KayitDurumu gorunenDurum(GuvenBilgisi b) {
  if (b.kendiOnerimBekliyor) return KayitDurumu.onayBekliyor;
  if (b.acikRaporSayisi > 0) return KayitDurumu.inceleniyor;
  if (b.kayitDogrulandi || b.dogrulamaZamani != null) {
    return KayitDurumu.dogrulandi;
  }
  return KayitDurumu.henuzDogrulanmadi;
}

/// Bir durumun tüm görünümü tek yerden gelir: rozet, iğne, süzgeç ve açıklama paneli
/// hep bu eşlemeyi kullanır.
@immutable
class DurumStili {
  const DurumStili({
    required this.ikon,
    required this.igneSekli,
    required this.metin,
    required this.zemin,
    required this.halka,
    required this.igne,
    this.igneKonturu,
    this.igneIkonu,
  });

  final IconData ikon;
  final IgneSekli igneSekli;
  final Color metin;
  final Color zemin;
  final Color halka;

  /// İğnenin dolgu rengi.
  final Color igne;

  /// Dolgusu beyaz olan iğnenin kontur rengi (yalnızca bekleyen).
  final Color? igneKonturu;

  /// İğnenin içindeki ikon farklıysa (ör. üçgen iğnede ünlem; üçgen içinde üçgen olmasın).
  final IconData? igneIkonu;

  IconData get igneninIkonu => igneIkonu ?? ikon;
}

DurumStili durumStili(KayitDurumu durum) => _stiller[durum]!;

/// Durumun tek etiketi (sözlükten).
String durumEtiketi(KayitDurumu durum, UygulamaMetinleri m) => switch (durum) {
      KayitDurumu.dogrulandi => m.durumDogrulandi,
      KayitDurumu.inceleniyor => m.durumInceleniyor,
      KayitDurumu.henuzDogrulanmadi => m.durumHenuzDogrulanmadi,
      KayitDurumu.onayBekliyor => m.durumOnayBekliyor,
    };

/// Bir cümlelik anlam (açıklama panelinde); durumun ne anlama gelmediğini de söyler.
String durumAciklamasi(KayitDurumu durum, UygulamaMetinleri m) =>
    switch (durum) {
      KayitDurumu.dogrulandi => m.durumDogrulandiAciklama,
      KayitDurumu.inceleniyor => m.durumInceleniyorAciklama,
      KayitDurumu.henuzDogrulanmadi => m.durumHenuzDogrulanmadiAciklama,
      KayitDurumu.onayBekliyor => m.durumOnayBekliyorAciklama,
    };

const _stiller = <KayitDurumu, DurumStili>{
  KayitDurumu.dogrulandi: DurumStili(
    ikon: Icons.verified_user_outlined,
    igneSekli: IgneSekli.damla,
    metin: DurumRenkleri.dogrulandiMetin,
    zemin: DurumRenkleri.dogrulandiZemin,
    halka: DurumRenkleri.dogrulandiHalka,
    igne: DurumRenkleri.dogrulandiHalka,
  ),
  KayitDurumu.inceleniyor: DurumStili(
    ikon: Icons.warning_amber_rounded,
    igneIkonu: Icons.priority_high,
    igneSekli: IgneSekli.ucgen,
    metin: DurumRenkleri.inceleniyorMetin,
    zemin: DurumRenkleri.inceleniyorZemin,
    halka: DurumRenkleri.inceleniyorHalka,
    igne: DurumRenkleri.inceleniyorHalka,
  ),
  KayitDurumu.henuzDogrulanmadi: DurumStili(
    ikon: Icons.help_outline,
    igneSekli: IgneSekli.kare,
    metin: DurumRenkleri.henuzDogrulanmadiMetin,
    zemin: DurumRenkleri.henuzDogrulanmadiZemin,
    halka: DurumRenkleri.henuzDogrulanmadiHalka,
    igne: DurumRenkleri.henuzDogrulanmadiHalka,
  ),
  KayitDurumu.onayBekliyor: DurumStili(
    ikon: Icons.schedule,
    igneSekli: IgneSekli.kesikDaire,
    metin: DurumRenkleri.onayBekliyorMetin,
    zemin: DurumRenkleri.onayBekliyorZemin,
    halka: DurumRenkleri.onayBekliyorHalka,
    igne: Renkler.yuzey,
    igneKonturu: DurumRenkleri.onayBekliyorHalka,
  ),
};
