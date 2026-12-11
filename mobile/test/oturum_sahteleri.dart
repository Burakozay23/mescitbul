// Oturum testleri için sahte kasa, Google girişi ve kimlik deposu (ağa ve telefona ihtiyaç
// duymaz).

import 'package:dio/dio.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/features/oturum/data/google_girisi.dart';
import 'package:mescitbul/features/oturum/data/kart_kasasi.dart';
import 'package:mescitbul/features/oturum/data/kimlik_deposu.dart';
import 'package:mescitbul/features/oturum/data/oturum_modelleri.dart';
import 'package:mescitbul/features/oturum/oturum_denetleyici.dart';

const ornekKullanici = Kullanici(
  id: '11111111-1111-1111-1111-111111111111',
  eposta: 'deneme@example.com',
  gorunenAd: 'Deneme Kullanıcı',
  rol: 'kullanici',
);

class SahteKartKasasi implements KartKasasi {
  SahteKartKasasi([this.kayit]);

  SaklananOturum? kayit;

  @override
  Future<SaklananOturum?> oku() async => kayit;

  @override
  Future<void> yaz(SaklananOturum oturum) async => kayit = oturum;

  @override
  Future<void> sil() async => kayit = null;
}

class SahteGoogleGirisi implements GoogleGirisi {
  SahteGoogleGirisi({
    this.yapilandirildi = true,
    this.sessiz,
    this.etkilesimli = 'etkilesimli-belge',
  });

  @override
  bool yapilandirildi;

  /// Sessiz girişte dönecek belge (null: daha önce izin verilmiş hesap yok)
  String? sessiz;

  /// Hesap seçme ekranından dönecek belge (null: kullanıcı vazgeçti)
  String? etkilesimli;
  int sessizSayisi = 0;
  int cikisSayisi = 0;

  @override
  Future<String?> sessizBelge() async {
    sessizSayisi++;
    return sessiz;
  }

  @override
  Future<String?> belgeAl() async => etkilesimli;

  @override
  Future<void> cikis() async => cikisSayisi++;
}

/// Kartları sırayla numaralar: "erisim-1"/"yenileme-1", "erisim-2"/"yenileme-2" ...
class SahteKimlikDeposu extends KimlikDeposu {
  SahteKimlikDeposu() : super(Dio());

  int _sayac = 0;
  final yenilenenler = <String>[];
  final girisBelgeleri = <String>[];
  final cikislar = <String>[];

  ApiHatasi? yenilemeHatasi;
  ApiHatasi? girisHatasi;
  ApiHatasi? cikisHatasi;

  /// Yenileme yanıtı bu kadar bekletilir (eşzamanlı istek testi için)
  Duration gecikme = Duration.zero;

  Kartlar _yeni() {
    _sayac++;
    return Kartlar(
      erisimKarti: 'erisim-$_sayac',
      erisimSuresi: const Duration(minutes: 15),
      yenilemeKarti: 'yenileme-$_sayac',
      kullanici: ornekKullanici,
    );
  }

  @override
  Future<Kartlar> googleIleGiris(String kimlikBelgesi) async {
    girisBelgeleri.add(kimlikBelgesi);
    final h = girisHatasi;
    if (h != null) throw h;
    return _yeni();
  }

  @override
  Future<Kartlar> yenile(String yenilemeKarti) async {
    yenilenenler.add(yenilemeKarti);
    await Future<void>.delayed(gecikme);
    final h = yenilemeHatasi;
    if (h != null) throw h;
    return _yeni();
  }

  @override
  Future<void> cikis(String yenilemeKarti) async {
    cikislar.add(yenilemeKarti);
    final h = cikisHatasi;
    if (h != null) throw h;
  }
}

/// Uygulama ya da ekran testlerinde oturum sağlayıcılarını sahteleriyle değiştirir.
List<Override> oturumSahteleri({
  SahteKartKasasi? kasa,
  SahteGoogleGirisi? google,
  SahteKimlikDeposu? depo,
}) =>
    [
      kartKasasiSaglayici.overrideWithValue(kasa ?? SahteKartKasasi()),
      googleGirisiSaglayici.overrideWithValue(google ?? SahteGoogleGirisi()),
      kimlikDeposuSaglayici.overrideWithValue(depo ?? SahteKimlikDeposu()),
    ];
