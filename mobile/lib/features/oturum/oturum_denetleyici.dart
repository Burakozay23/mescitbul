import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/ag/api_istemcisi.dart';
import 'data/google_girisi.dart';
import 'data/kart_kasasi.dart';
import 'data/kimlik_deposu.dart';
import 'data/oturum_modelleri.dart';

final kartKasasiSaglayici = Provider<KartKasasi>((ref) => GuvenliKartKasasi());

final googleGirisiSaglayici =
    Provider<GoogleGirisi>((ref) => CihazGoogleGirisi());

final kimlikDeposuSaglayici = Provider<KimlikDeposu>((ref) {
  final dio = apiIstemcisiOlustur();
  ref.onDispose(dio.close);
  return KimlikDeposu(dio);
});

final oturumSaglayici =
    NotifierProvider<OturumDenetleyici, OturumDurumu>(OturumDenetleyici.new);

/// Oturumun tek sahibi.
///
/// Kullanıcı isteği (12 Aralık 2026): "Bir kere Google ile girsin, bir daha çıkış olmasın."
/// Bu yüzden kullanıcı kendisi "Çıkış yap" demedikçe hiçbir adım giriş ekranı göstermez:
/// 1. Erişim kartı (15 dk) bitince yenileme kartıyla sessizce yenisi alınır.
/// 2. Yenileme kartı da geçersizse (ör. 90 gün hiç açılmadı) Google'dan sessizce yeni belge
///    alınıp yeniden girilir.
/// 3. O da olmazsa (Google hesabı telefondan kaldırıldı vb.) kullanıcı misafir olur; harita
///    çalışmaya devam eder, yalnızca katkı için tekrar giriş istenir.
/// Ağ yoksa oturum kapatılmaz; kayıtlı kullanıcı bilgisiyle devam edilir.
class OturumDenetleyici extends Notifier<OturumDurumu> {
  /// Erişim kartını süresi dolmadan biraz önce yenile (saat farkı ve yoldaki istek için pay)
  static const _erkenYenileme = Duration(seconds: 30);

  late final KartKasasi _kasa = ref.read(kartKasasiSaglayici);
  late final GoogleGirisi _google = ref.read(googleGirisiSaglayici);
  late final KimlikDeposu _depo = ref.read(kimlikDeposuSaglayici);

  String? _yenilemeKarti;
  String? _erisimKarti;
  DateTime? _erisimBitisi;

  /// Aynı anda birden fazla istek kart isterse tek bir yenileme yapılır. İki ayrı yenileme
  /// isteği gitseydi sunucu ikincisini "eski kart tekrar kullanıldı" sayabilirdi.
  Future<String?>? _surenYenileme;

  @override
  OturumDurumu build() {
    Future.microtask(_baslat);
    return const OturumYukleniyor();
  }

  bool get googleHazir => _google.yapilandirildi;

  Future<void> _baslat() async {
    SaklananOturum? kayit;
    try {
      kayit = await _kasa.oku();
    } catch (hata) {
      debugPrint('Saklanan oturum okunamadı: $hata');
    }
    if (!ref.mounted) return;

    if (kayit != null) {
      _yenilemeKarti = kayit.yenilemeKarti;
      state = GirisYapildi(kayit.kullanici);
      // Kartı şimdiden tazele; ağ yoksa sorun değil, ilk gerçek istekte tekrar denenir
      unawaited(
        erisimKarti().then(
          (_) {},
          onError: (Object hata) {
            debugPrint('Açılışta kart yenilenemedi: $hata');
          },
        ),
      );
      return;
    }

    // Uygulama silinip yeniden kurulduysa, daha önce izin verilen Google hesabıyla sessizce gir
    if (_google.yapilandirildi) {
      try {
        await _sessizGoogle();
        return;
      } catch (hata) {
        debugPrint('Açılışta sessiz giriş olmadı: $hata');
      }
    }
    if (ref.mounted && state is OturumYukleniyor) state = const Misafir();
  }

  /// Geçerli bir erişim kartı döner; gerekirse sessizce yeniler. Giriş yoksa null.
  /// Ağ hatası [ApiHatasi] olarak fırlatılır (oturum kapanmaz).
  Future<String?> erisimKarti({bool zorla = false}) {
    if (state is! GirisYapildi || _yenilemeKarti == null) {
      return Future.value(null);
    }
    final kart = _erisimKarti;
    final bitis = _erisimBitisi;
    if (!zorla &&
        kart != null &&
        bitis != null &&
        DateTime.now().isBefore(bitis.subtract(_erkenYenileme))) {
      return Future.value(kart);
    }
    return _surenYenileme ??=
        _yenile().whenComplete(() => _surenYenileme = null);
  }

  Future<String?> _yenile() async {
    try {
      final kartlar = await _depo.yenile(_yenilemeKarti!);
      await _kaydet(kartlar);
      return kartlar.erisimKarti;
    } on ApiHatasi catch (hata) {
      if (hata.kod == 'HESAP_KAPALI') {
        await _misafireDon();
        return null;
      }
      if (hata.durumKodu != 401) {
        rethrow; // ağ ya da sunucu sorunu: oturumu koru
      }
      debugPrint(
          'Yenileme kartı geçmedi (${hata.kod}); Google ile sessiz giriş deneniyor',);
      return _sessizGoogle();
    }
  }

  /// Google'dan ekran göstermeden belge alıp sunucuya girer. Olmazsa misafire döner.
  Future<String?> _sessizGoogle() async {
    final belge = await _google.sessizBelge();
    if (belge == null) {
      await _misafireDon();
      return null;
    }
    try {
      final kartlar = await _depo.googleIleGiris(belge);
      await _kaydet(kartlar);
      return kartlar.erisimKarti;
    } on ApiHatasi catch (hata) {
      if (hata.durumKodu == 401 || hata.durumKodu == 403) {
        await _misafireDon();
        return null;
      }
      rethrow;
    }
  }

  /// Kullanıcının "Google ile giriş yap" düğmesi. Vazgeçerse false döner.
  /// Hata [ApiHatasi] ya da [GoogleGirisHatasi] olarak fırlatılır.
  Future<bool> googleIleGiris() async {
    final belge = await _google.belgeAl();
    if (belge == null) return false;
    final kartlar = await _depo.googleIleGiris(belge);
    await _kaydet(kartlar);
    return true;
  }

  /// Yalnızca kullanıcı isteyince. Sunucuya ulaşılamasa da telefondaki oturum silinir.
  Future<void> cikisYap() async {
    final kart = _yenilemeKarti;
    if (kart != null) {
      try {
        await _depo.cikis(kart);
      } catch (hata) {
        debugPrint(
            'Sunucuda çıkış yapılamadı (kart süresi dolunca geçersiz olur): $hata',);
      }
    }
    try {
      await _google.cikis();
    } catch (hata) {
      debugPrint('Google çıkışı yapılamadı: $hata');
    }
    await _misafireDon();
  }

  Future<void> _kaydet(Kartlar kartlar) async {
    _yenilemeKarti = kartlar.yenilemeKarti;
    _erisimKarti = kartlar.erisimKarti;
    _erisimBitisi = DateTime.now().add(kartlar.erisimSuresi);
    // Önce telefona yazılır: uygulama tam şimdi kapanırsa yeni kart kaybolmasın
    try {
      await _kasa.yaz(
        SaklananOturum(
          yenilemeKarti: kartlar.yenilemeKarti,
          kullanici: kartlar.kullanici,
        ),
      );
    } catch (hata) {
      // Bu açılışta oturum bellekte sürer; sonraki açılışta gerekirse Google ile sessiz girilir
      debugPrint('Oturum telefona yazılamadı: $hata');
    }
    if (ref.mounted) state = GirisYapildi(kartlar.kullanici);
  }

  Future<void> _misafireDon() async {
    _yenilemeKarti = null;
    _erisimKarti = null;
    _erisimBitisi = null;
    try {
      await _kasa.sil();
    } catch (hata) {
      debugPrint('Saklanan oturum silinemedi: $hata');
    }
    if (ref.mounted) state = const Misafir();
  }
}
