import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'uygulama_metinleri_tr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of UygulamaMetinleri
/// returned by `UygulamaMetinleri.of(context)`.
///
/// Applications need to include `UygulamaMetinleri.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/uygulama_metinleri.dart';
///
/// return MaterialApp(
///   localizationsDelegates: UygulamaMetinleri.localizationsDelegates,
///   supportedLocales: UygulamaMetinleri.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the UygulamaMetinleri.supportedLocales
/// property.
abstract class UygulamaMetinleri {
  UygulamaMetinleri(String locale)
      : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static UygulamaMetinleri of(BuildContext context) {
    return Localizations.of<UygulamaMetinleri>(context, UygulamaMetinleri)!;
  }

  static const LocalizationsDelegate<UygulamaMetinleri> delegate =
      _UygulamaMetinleriDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
    delegate,
    GlobalMaterialLocalizations.delegate,
    GlobalCupertinoLocalizations.delegate,
    GlobalWidgetsLocalizations.delegate,
  ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[Locale('tr')];

  /// No description provided for @uygulamaAdi.
  ///
  /// In tr, this message translates to:
  /// **'MescitBul'**
  String get uygulamaAdi;

  /// No description provided for @sekmeHarita.
  ///
  /// In tr, this message translates to:
  /// **'Harita'**
  String get sekmeHarita;

  /// Alt menüdeki bildirim düğmesi. 'Katkı' bağış gibi okunabildiği için 'Bildir' (9 Aralık 2026).
  ///
  /// In tr, this message translates to:
  /// **'Bildir'**
  String get sekmeKatki;

  /// No description provided for @sekmeNamazVakitleri.
  ///
  /// In tr, this message translates to:
  /// **'Vakitler'**
  String get sekmeNamazVakitleri;

  /// No description provided for @sekmeProfil.
  ///
  /// In tr, this message translates to:
  /// **'Profil'**
  String get sekmeProfil;

  /// No description provided for @bilesenVitrini.
  ///
  /// In tr, this message translates to:
  /// **'Bileşen vitrini (geliştirme)'**
  String get bilesenVitrini;

  /// No description provided for @namazVakitleriYakinda.
  ///
  /// In tr, this message translates to:
  /// **'Namaz vakitleri bir sonraki aşamalarda eklenecek.'**
  String get namazVakitleriYakinda;

  /// No description provided for @katkiBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Ne bildirmek istersin?'**
  String get katkiBaslik;

  /// No description provided for @katkiYeniMescit.
  ///
  /// In tr, this message translates to:
  /// **'Yeni mescit ekle'**
  String get katkiYeniMescit;

  /// No description provided for @katkiHataliKayit.
  ///
  /// In tr, this message translates to:
  /// **'Hatalı kayıt bildir'**
  String get katkiHataliKayit;

  /// No description provided for @katkiYakinda.
  ///
  /// In tr, this message translates to:
  /// **'Bildirim akışları bir sonraki aşamada eklenecek. Haritayı ve aramayı şimdiden kullanabilirsin.'**
  String get katkiYakinda;

  /// No description provided for @aramaIpucu.
  ///
  /// In tr, this message translates to:
  /// **'Mescit, AVM veya istasyon ara'**
  String get aramaIpucu;

  /// No description provided for @suzgecKadinlar.
  ///
  /// In tr, this message translates to:
  /// **'Kadınlar bölümü'**
  String get suzgecKadinlar;

  /// No description provided for @suzgecEngelli.
  ///
  /// In tr, this message translates to:
  /// **'Engelli girişi'**
  String get suzgecEngelli;

  /// No description provided for @suzgecMescit.
  ///
  /// In tr, this message translates to:
  /// **'Mescitler'**
  String get suzgecMescit;

  /// No description provided for @konumum.
  ///
  /// In tr, this message translates to:
  /// **'Konumum'**
  String get konumum;

  /// No description provided for @konumAliniyor.
  ///
  /// In tr, this message translates to:
  /// **'Konum alınıyor'**
  String get konumAliniyor;

  /// No description provided for @yolTarifi.
  ///
  /// In tr, this message translates to:
  /// **'Yol tarifi'**
  String get yolTarifi;

  /// No description provided for @detay.
  ///
  /// In tr, this message translates to:
  /// **'Detay'**
  String get detay;

  /// No description provided for @yolTarifiAcilamadi.
  ///
  /// In tr, this message translates to:
  /// **'Harita uygulaması açılamadı.'**
  String get yolTarifiAcilamadi;

  /// No description provided for @mesafeIcinIzin.
  ///
  /// In tr, this message translates to:
  /// **'Mesafe için konum izni gerekli'**
  String get mesafeIcinIzin;

  /// No description provided for @yuruyerek.
  ///
  /// In tr, this message translates to:
  /// **'yürüyerek'**
  String get yuruyerek;

  /// No description provided for @arabayla.
  ///
  /// In tr, this message translates to:
  /// **'arabayla, yaklaşık'**
  String get arabayla;

  /// No description provided for @yakinlastir.
  ///
  /// In tr, this message translates to:
  /// **'Mescitleri görmek için haritayı yakınlaştır.'**
  String get yakinlastir;

  /// No description provided for @cokFazlaSonuc.
  ///
  /// In tr, this message translates to:
  /// **'Bu alanda çok fazla kayıt var; yakınlaştırınca hepsi görünür.'**
  String get cokFazlaSonuc;

  /// No description provided for @tekrarDene.
  ///
  /// In tr, this message translates to:
  /// **'Tekrar dene'**
  String get tekrarDene;

  /// No description provided for @bosSuzgecli.
  ///
  /// In tr, this message translates to:
  /// **'Bu süzgeçlerle mescit bulunamadı'**
  String get bosSuzgecli;

  /// No description provided for @bosSuzgecsiz.
  ///
  /// In tr, this message translates to:
  /// **'Bu alanda kayıtlı mescit yok'**
  String get bosSuzgecsiz;

  /// No description provided for @bosAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Haritayı kaydırabilir ya da uzaklaştırabilirsin.'**
  String get bosAciklama;

  /// No description provided for @suzgecleriTemizle.
  ///
  /// In tr, this message translates to:
  /// **'Süzgeçleri temizle'**
  String get suzgecleriTemizle;

  /// No description provided for @geri.
  ///
  /// In tr, this message translates to:
  /// **'Geri'**
  String get geri;

  /// No description provided for @temizle.
  ///
  /// In tr, this message translates to:
  /// **'Temizle'**
  String get temizle;

  /// No description provided for @aramaEnAz.
  ///
  /// In tr, this message translates to:
  /// **'Cami, mescit, istasyon ya da semt adı yaz (en az 2 harf).'**
  String get aramaEnAz;

  /// No description provided for @hizliBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Yakındakiler'**
  String get hizliBaslik;

  /// No description provided for @hizliMetro.
  ///
  /// In tr, this message translates to:
  /// **'Metro'**
  String get hizliMetro;

  /// No description provided for @hizliMarmaray.
  ///
  /// In tr, this message translates to:
  /// **'Marmaray'**
  String get hizliMarmaray;

  /// No description provided for @hizliMescit.
  ///
  /// In tr, this message translates to:
  /// **'Mescitler'**
  String get hizliMescit;

  /// No description provided for @bolgelerBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Semtler ve şehirler'**
  String get bolgelerBaslik;

  /// No description provided for @mescitlerBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Camiler ve mescitler'**
  String get mescitlerBaslik;

  /// No description provided for @sonucYokOneri.
  ///
  /// In tr, this message translates to:
  /// **'Yazımı kontrol et ya da bir semt adı dene.'**
  String get sonucYokOneri;

  /// No description provided for @yakindaSonucYok.
  ///
  /// In tr, this message translates to:
  /// **'Yakında bu türde kayıt yok.'**
  String get yakindaSonucYok;

  /// No description provided for @aramaKirpildi.
  ///
  /// In tr, this message translates to:
  /// **'İlk 20 sonuç gösteriliyor. Bir kelime daha yazarak daraltabilirsin.'**
  String get aramaKirpildi;

  /// No description provided for @ilEtiketi.
  ///
  /// In tr, this message translates to:
  /// **'İl'**
  String get ilEtiketi;

  /// No description provided for @izinBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Konum izni'**
  String get izinBaslik;

  /// No description provided for @izinAciklama.
  ///
  /// In tr, this message translates to:
  /// **'En yakın mescidi ve yürüme mesafesini gösterebilmek için konumuna ihtiyaç var. Konum yalnızca uygulama açıkken kullanılır ve kaydedilmez.'**
  String get izinAciklama;

  /// No description provided for @izinVer.
  ///
  /// In tr, this message translates to:
  /// **'Konum iznini ver'**
  String get izinVer;

  /// No description provided for @ayarlariAc.
  ///
  /// In tr, this message translates to:
  /// **'Ayarları aç'**
  String get ayarlariAc;

  /// No description provided for @konumuAc.
  ///
  /// In tr, this message translates to:
  /// **'Konumu aç'**
  String get konumuAc;

  /// No description provided for @izinKaliciRed.
  ///
  /// In tr, this message translates to:
  /// **'Konum izni daha önce kapatılmış. Ayarlardan MescitBul için konuma izin verebilirsin.'**
  String get izinKaliciRed;

  /// No description provided for @konumServisiKapali.
  ///
  /// In tr, this message translates to:
  /// **'Telefonunun konum servisi kapalı.'**
  String get konumServisiKapali;

  /// No description provided for @simdilikDegil.
  ///
  /// In tr, this message translates to:
  /// **'Şimdilik değil'**
  String get simdilikDegil;

  /// No description provided for @ilce.
  ///
  /// In tr, this message translates to:
  /// **'İlçe'**
  String get ilce;

  /// No description provided for @ilceVeIl.
  ///
  /// In tr, this message translates to:
  /// **'İlçe · {il}'**
  String ilceVeIl(String il);

  /// No description provided for @sonucYok.
  ///
  /// In tr, this message translates to:
  /// **'“{sorgu}” için sonuç yok'**
  String sonucYok(String sorgu);

  /// No description provided for @yakindakiBaslik.
  ///
  /// In tr, this message translates to:
  /// **'{etiket} · yakından uzağa'**
  String yakindakiBaslik(String etiket);

  /// Kart şeridinde kaçıncı kartta olunduğu
  ///
  /// In tr, this message translates to:
  /// **'{sira} / {toplam}'**
  String sayac(String sira, String toplam);

  /// İbadet yeri türü (backend: cami | mescit)
  ///
  /// In tr, this message translates to:
  /// **'{tur, select, mescit{Mescit} other{Cami}}'**
  String turEtiketi(String tur);

  /// No description provided for @durumDogrulandi.
  ///
  /// In tr, this message translates to:
  /// **'Doğrulandı'**
  String get durumDogrulandi;

  /// Doğrulama yöntemi (harita verisiyle eşleştirme ya da yerinde GPS + fotoğraf) API'de yok; metin ikisini de kapsar. Yöntem eklenince ayrı metinler yazılacak.
  ///
  /// In tr, this message translates to:
  /// **'Bu kaydın konumu kontrol edildi ve doğrulandı. Bu, mescidin şu anda açık olduğu anlamına gelmez.'**
  String get durumDogrulandiAciklama;

  /// No description provided for @durumInceleniyor.
  ///
  /// In tr, this message translates to:
  /// **'İnceleniyor'**
  String get durumInceleniyor;

  /// No description provided for @durumInceleniyorAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Bir kullanıcı bu kaydın hatalı olabileceğini bildirdi. Kayıt silinmedi; hatalı olduğu kesinleşmedi, inceleme sürüyor.'**
  String get durumInceleniyorAciklama;

  /// No description provided for @durumHenuzDogrulanmadi.
  ///
  /// In tr, this message translates to:
  /// **'Henüz doğrulanmadı'**
  String get durumHenuzDogrulanmadi;

  /// No description provided for @durumHenuzDogrulanmadiAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Konumu otomatik olarak bulundu; henüz kimse yerinde bakmadı. Gidersen doğrulayarak katkı yapabilirsin.'**
  String get durumHenuzDogrulanmadiAciklama;

  /// No description provided for @durumOnayBekliyor.
  ///
  /// In tr, this message translates to:
  /// **'Onay bekliyor'**
  String get durumOnayBekliyor;

  /// No description provided for @durumOnayBekliyorAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Önerin yöneticiye ulaştı; henüz incelenmedi. Onaylanana kadar yalnızca sen görürsün.'**
  String get durumOnayBekliyorAciklama;

  /// No description provided for @yontemGpsFotograf.
  ///
  /// In tr, this message translates to:
  /// **'GPS + fotoğraf'**
  String get yontemGpsFotograf;

  /// No description provided for @yontemSahaZiyareti.
  ///
  /// In tr, this message translates to:
  /// **'Saha ziyareti'**
  String get yontemSahaZiyareti;

  /// Durum rozetinin ekran okuyucu metni
  ///
  /// In tr, this message translates to:
  /// **'{durum}. {ayrinti}'**
  String rozetErisim(String durum, String ayrinti);

  /// No description provided for @hataZamanAsimi.
  ///
  /// In tr, this message translates to:
  /// **'Sunucu zamanında yanıt vermedi. Biraz sonra tekrar dene.'**
  String get hataZamanAsimi;

  /// No description provided for @hataBaglantiYok.
  ///
  /// In tr, this message translates to:
  /// **'Sunucuya ulaşılamadı. İnternet bağlantını kontrol et.'**
  String get hataBaglantiYok;

  /// No description provided for @hataBosYanit.
  ///
  /// In tr, this message translates to:
  /// **'Sunucudan boş yanıt geldi.'**
  String get hataBosYanit;

  /// No description provided for @hataBilinmeyen.
  ///
  /// In tr, this message translates to:
  /// **'Beklenmeyen bir hata oluştu ({durum}).'**
  String hataBilinmeyen(String durum);

  /// hataBilinmeyen içinde, HTTP durum kodu yokken
  ///
  /// In tr, this message translates to:
  /// **'yanıt yok'**
  String get yanitYok;

  /// No description provided for @mesafeMetre.
  ///
  /// In tr, this message translates to:
  /// **'{metre} m'**
  String mesafeMetre(String metre);

  /// No description provided for @mesafeKm.
  ///
  /// In tr, this message translates to:
  /// **'{km} km'**
  String mesafeKm(String km);

  /// No description provided for @sureDakika.
  ///
  /// In tr, this message translates to:
  /// **'{dakika} dk.'**
  String sureDakika(String dakika);

  /// No description provided for @sureSaat.
  ///
  /// In tr, this message translates to:
  /// **'{saat} sa.'**
  String sureSaat(String saat);

  /// No description provided for @sureSaatDakika.
  ///
  /// In tr, this message translates to:
  /// **'{saat} sa. {dakika} dk.'**
  String sureSaatDakika(String saat, String dakika);

  /// No description provided for @mesafeSure.
  ///
  /// In tr, this message translates to:
  /// **'{mesafe} · {sure}'**
  String mesafeSure(String mesafe, String sure);

  /// No description provided for @kumeErisim.
  ///
  /// In tr, this message translates to:
  /// **'{sayi} mescit bir arada. Yakınlaştırmak için dokun.'**
  String kumeErisim(String sayi);

  /// No description provided for @cipEtkin.
  ///
  /// In tr, this message translates to:
  /// **'{etiket}, {sayi} etkin'**
  String cipEtkin(String etiket, String sayi);

  /// No description provided for @suzgecler.
  ///
  /// In tr, this message translates to:
  /// **'Filtreler'**
  String get suzgecler;

  /// No description provided for @suzgecTur.
  ///
  /// In tr, this message translates to:
  /// **'Tür'**
  String get suzgecTur;

  /// No description provided for @suzgecHepsi.
  ///
  /// In tr, this message translates to:
  /// **'Hepsi'**
  String get suzgecHepsi;

  /// No description provided for @suzgecYalnizCami.
  ///
  /// In tr, this message translates to:
  /// **'Yalnızca cami'**
  String get suzgecYalnizCami;

  /// No description provided for @suzgecYalnizMescit.
  ///
  /// In tr, this message translates to:
  /// **'Yalnızca mescit'**
  String get suzgecYalnizMescit;

  /// No description provided for @suzgecYer.
  ///
  /// In tr, this message translates to:
  /// **'Bulunduğu yer'**
  String get suzgecYer;

  /// No description provided for @suzgecOlanaklar.
  ///
  /// In tr, this message translates to:
  /// **'Olanaklar'**
  String get suzgecOlanaklar;

  /// No description provided for @suzgecOlanaklarAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Seçtiklerinin hepsi olan yerler gösterilir.'**
  String get suzgecOlanaklarAciklama;

  /// No description provided for @suzgecGoster.
  ///
  /// In tr, this message translates to:
  /// **'Sonuçları göster'**
  String get suzgecGoster;

  /// No description provided for @detayBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Mescit bilgileri'**
  String get detayBaslik;

  /// No description provided for @detayAdres.
  ///
  /// In tr, this message translates to:
  /// **'Adres'**
  String get detayAdres;

  /// No description provided for @detayNasilBulunur.
  ///
  /// In tr, this message translates to:
  /// **'Nasıl bulunur'**
  String get detayNasilBulunur;

  /// No description provided for @detayBina.
  ///
  /// In tr, this message translates to:
  /// **'Bina'**
  String get detayBina;

  /// No description provided for @detayKat.
  ///
  /// In tr, this message translates to:
  /// **'Kat'**
  String get detayKat;

  /// No description provided for @detayTarif.
  ///
  /// In tr, this message translates to:
  /// **'Tarif'**
  String get detayTarif;

  /// No description provided for @detayAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Açıklama'**
  String get detayAciklama;

  /// No description provided for @detayOlanaklar.
  ///
  /// In tr, this message translates to:
  /// **'Olanaklar'**
  String get detayOlanaklar;

  /// No description provided for @detayOlanakYok.
  ///
  /// In tr, this message translates to:
  /// **'Bu kayıt için olanak bilgisi henüz yok.'**
  String get detayOlanakYok;

  /// No description provided for @ozellikVar.
  ///
  /// In tr, this message translates to:
  /// **'Var'**
  String get ozellikVar;

  /// No description provided for @ozellikYok.
  ///
  /// In tr, this message translates to:
  /// **'Yok'**
  String get ozellikYok;

  /// Ekran okuyucu: özellik adı ve var/yok
  ///
  /// In tr, this message translates to:
  /// **'{etiket}: {durum}'**
  String ozellikDurumu(String etiket, String durum);

  /// No description provided for @hesabim.
  ///
  /// In tr, this message translates to:
  /// **'Hesabım'**
  String get hesabim;

  /// No description provided for @profilMisafirAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Haritayı, aramayı ve mescit bilgilerini giriş yapmadan kullanabilirsin. Yeni mescit önermek ya da hatalı kaydı bildirmek için Google hesabınla bir kez giriş yapman yeterli; bir daha sorulmaz.'**
  String get profilMisafirAciklama;

  /// No description provided for @googleIleGiris.
  ///
  /// In tr, this message translates to:
  /// **'Google ile giriş yap'**
  String get googleIleGiris;

  /// No description provided for @girisYapiliyor.
  ///
  /// In tr, this message translates to:
  /// **'Giriş yapılıyor…'**
  String get girisYapiliyor;

  /// No description provided for @girisKapali.
  ///
  /// In tr, this message translates to:
  /// **'Bu sürümde giriş henüz açık değil.'**
  String get girisKapali;

  /// No description provided for @girisHatasi.
  ///
  /// In tr, this message translates to:
  /// **'Giriş yapılamadı. Lütfen tekrar dene.'**
  String get girisHatasi;

  /// No description provided for @girisYapildiBilgi.
  ///
  /// In tr, this message translates to:
  /// **'Giriş yapıldı. Bu telefonda tekrar giriş yapman gerekmeyecek.'**
  String get girisYapildiBilgi;

  /// No description provided for @cikisYap.
  ///
  /// In tr, this message translates to:
  /// **'Çıkış yap'**
  String get cikisYap;

  /// No description provided for @cikisOnayBaslik.
  ///
  /// In tr, this message translates to:
  /// **'Çıkış yapılsın mı?'**
  String get cikisOnayBaslik;

  /// No description provided for @cikisOnayAciklama.
  ///
  /// In tr, this message translates to:
  /// **'Haritayı kullanmaya devam edebilirsin. Yeniden katkıda bulunmak için tekrar giriş yapman gerekir.'**
  String get cikisOnayAciklama;

  /// No description provided for @vazgec.
  ///
  /// In tr, this message translates to:
  /// **'Vazgeç'**
  String get vazgec;

  /// No description provided for @hakkinda.
  ///
  /// In tr, this message translates to:
  /// **'Hakkında'**
  String get hakkinda;

  /// No description provided for @osmAtfi.
  ///
  /// In tr, this message translates to:
  /// **'Konumların bir kısmı OpenStreetMap verisinden üretildi. © OpenStreetMap katkıcıları, ODbL lisansıyla.'**
  String get osmAtfi;

  /// No description provided for @osmLisansi.
  ///
  /// In tr, this message translates to:
  /// **'OpenStreetMap lisansını aç'**
  String get osmLisansi;

  /// No description provided for @baglantiAcilamadi.
  ///
  /// In tr, this message translates to:
  /// **'Bağlantı açılamadı.'**
  String get baglantiAcilamadi;

  /// No description provided for @katkiGirisGerekli.
  ///
  /// In tr, this message translates to:
  /// **'Katkıda bulunmak için Google hesabınla bir kez giriş yap. Haritayı giriş yapmadan kullanmaya devam edebilirsin.'**
  String get katkiGirisGerekli;
}

class _UygulamaMetinleriDelegate
    extends LocalizationsDelegate<UygulamaMetinleri> {
  const _UygulamaMetinleriDelegate();

  @override
  Future<UygulamaMetinleri> load(Locale locale) {
    return SynchronousFuture<UygulamaMetinleri>(
        lookupUygulamaMetinleri(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['tr'].contains(locale.languageCode);

  @override
  bool shouldReload(_UygulamaMetinleriDelegate old) => false;
}

UygulamaMetinleri lookupUygulamaMetinleri(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'tr':
      return UygulamaMetinleriTr();
  }

  throw FlutterError(
      'UygulamaMetinleri.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
