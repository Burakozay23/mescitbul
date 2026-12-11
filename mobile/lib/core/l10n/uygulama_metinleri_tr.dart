// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'uygulama_metinleri.dart';

// ignore_for_file: type=lint

/// The translations for Turkish (`tr`).
class UygulamaMetinleriTr extends UygulamaMetinleri {
  UygulamaMetinleriTr([String locale = 'tr']) : super(locale);

  @override
  String get uygulamaAdi => 'MescitBul';

  @override
  String get sekmeHarita => 'Harita';

  @override
  String get sekmeKatki => 'Bildir';

  @override
  String get sekmeNamazVakitleri => 'Vakitler';

  @override
  String get sekmeProfil => 'Profil';

  @override
  String get bilesenVitrini => 'Bileşen vitrini (geliştirme)';

  @override
  String get namazVakitleriYakinda =>
      'Namaz vakitleri bir sonraki aşamalarda eklenecek.';

  @override
  String get katkiBaslik => 'Ne bildirmek istersin?';

  @override
  String get katkiYeniMescit => 'Yeni mescit ekle';

  @override
  String get katkiHataliKayit => 'Hatalı kayıt bildir';

  @override
  String get katkiYakinda =>
      'Bildirim akışları bir sonraki aşamada eklenecek. Haritayı ve aramayı şimdiden kullanabilirsin.';

  @override
  String get aramaIpucu => 'Mescit, AVM veya istasyon ara';

  @override
  String get suzgecKadinlar => 'Kadınlar bölümü';

  @override
  String get suzgecEngelli => 'Engelli girişi';

  @override
  String get suzgecMescit => 'Mescitler';

  @override
  String get konumum => 'Konumum';

  @override
  String get konumAliniyor => 'Konum alınıyor';

  @override
  String get yolTarifi => 'Yol tarifi';

  @override
  String get detay => 'Detay';

  @override
  String get yolTarifiAcilamadi => 'Harita uygulaması açılamadı.';

  @override
  String get mesafeIcinIzin => 'Mesafe için konum izni gerekli';

  @override
  String get yuruyerek => 'yürüyerek';

  @override
  String get arabayla => 'arabayla, yaklaşık';

  @override
  String get yakinlastir => 'Mescitleri görmek için haritayı yakınlaştır.';

  @override
  String get cokFazlaSonuc =>
      'Bu alanda çok fazla kayıt var; yakınlaştırınca hepsi görünür.';

  @override
  String get tekrarDene => 'Tekrar dene';

  @override
  String get bosSuzgecli => 'Bu süzgeçlerle mescit bulunamadı';

  @override
  String get bosSuzgecsiz => 'Bu alanda kayıtlı mescit yok';

  @override
  String get bosAciklama => 'Haritayı kaydırabilir ya da uzaklaştırabilirsin.';

  @override
  String get suzgecleriTemizle => 'Süzgeçleri temizle';

  @override
  String get geri => 'Geri';

  @override
  String get temizle => 'Temizle';

  @override
  String get aramaEnAz =>
      'Cami, mescit, istasyon ya da semt adı yaz (en az 2 harf).';

  @override
  String get hizliBaslik => 'Yakındakiler';

  @override
  String get hizliMetro => 'Metro';

  @override
  String get hizliMarmaray => 'Marmaray';

  @override
  String get hizliMescit => 'Mescitler';

  @override
  String get bolgelerBaslik => 'Semtler ve şehirler';

  @override
  String get mescitlerBaslik => 'Camiler ve mescitler';

  @override
  String get sonucYokOneri => 'Yazımı kontrol et ya da bir semt adı dene.';

  @override
  String get yakindaSonucYok => 'Yakında bu türde kayıt yok.';

  @override
  String get aramaKirpildi =>
      'İlk 20 sonuç gösteriliyor. Bir kelime daha yazarak daraltabilirsin.';

  @override
  String get ilEtiketi => 'İl';

  @override
  String get izinBaslik => 'Konum izni';

  @override
  String get izinAciklama =>
      'En yakın mescidi ve yürüme mesafesini gösterebilmek için konumuna ihtiyaç var. Konum yalnızca uygulama açıkken kullanılır ve kaydedilmez.';

  @override
  String get izinVer => 'Konum iznini ver';

  @override
  String get ayarlariAc => 'Ayarları aç';

  @override
  String get konumuAc => 'Konumu aç';

  @override
  String get izinKaliciRed =>
      'Konum izni daha önce kapatılmış. Ayarlardan MescitBul için konuma izin verebilirsin.';

  @override
  String get konumServisiKapali => 'Telefonunun konum servisi kapalı.';

  @override
  String get simdilikDegil => 'Şimdilik değil';

  @override
  String get ilce => 'İlçe';

  @override
  String ilceVeIl(String il) {
    return 'İlçe · $il';
  }

  @override
  String sonucYok(String sorgu) {
    return '“$sorgu” için sonuç yok';
  }

  @override
  String yakindakiBaslik(String etiket) {
    return '$etiket · yakından uzağa';
  }

  @override
  String sayac(String sira, String toplam) {
    return '$sira / $toplam';
  }

  @override
  String turEtiketi(String tur) {
    String _temp0 = intl.Intl.selectLogic(
      tur,
      {
        'mescit': 'Mescit',
        'other': 'Cami',
      },
    );
    return '$_temp0';
  }

  @override
  String get durumDogrulandi => 'Doğrulandı';

  @override
  String get durumDogrulandiAciklama =>
      'Bu kaydın konumu kontrol edildi ve doğrulandı. Bu, mescidin şu anda açık olduğu anlamına gelmez.';

  @override
  String get durumInceleniyor => 'İnceleniyor';

  @override
  String get durumInceleniyorAciklama =>
      'Bir kullanıcı bu kaydın hatalı olabileceğini bildirdi. Kayıt silinmedi; hatalı olduğu kesinleşmedi, inceleme sürüyor.';

  @override
  String get durumHenuzDogrulanmadi => 'Henüz doğrulanmadı';

  @override
  String get durumHenuzDogrulanmadiAciklama =>
      'Konumu otomatik olarak bulundu; henüz kimse yerinde bakmadı. Gidersen doğrulayarak katkı yapabilirsin.';

  @override
  String get durumOnayBekliyor => 'Onay bekliyor';

  @override
  String get durumOnayBekliyorAciklama =>
      'Önerin yöneticiye ulaştı; henüz incelenmedi. Onaylanana kadar yalnızca sen görürsün.';

  @override
  String get yontemGpsFotograf => 'GPS + fotoğraf';

  @override
  String get yontemSahaZiyareti => 'Saha ziyareti';

  @override
  String rozetErisim(String durum, String ayrinti) {
    return '$durum. $ayrinti';
  }

  @override
  String get hataZamanAsimi =>
      'Sunucu zamanında yanıt vermedi. Biraz sonra tekrar dene.';

  @override
  String get hataBaglantiYok =>
      'Sunucuya ulaşılamadı. İnternet bağlantını kontrol et.';

  @override
  String get hataBosYanit => 'Sunucudan boş yanıt geldi.';

  @override
  String hataBilinmeyen(String durum) {
    return 'Beklenmeyen bir hata oluştu ($durum).';
  }

  @override
  String get yanitYok => 'yanıt yok';

  @override
  String mesafeMetre(String metre) {
    return '$metre m';
  }

  @override
  String mesafeKm(String km) {
    return '$km km';
  }

  @override
  String sureDakika(String dakika) {
    return '$dakika dk.';
  }

  @override
  String sureSaat(String saat) {
    return '$saat sa.';
  }

  @override
  String sureSaatDakika(String saat, String dakika) {
    return '$saat sa. $dakika dk.';
  }

  @override
  String mesafeSure(String mesafe, String sure) {
    return '$mesafe · $sure';
  }

  @override
  String kumeErisim(String sayi) {
    return '$sayi mescit bir arada. Yakınlaştırmak için dokun.';
  }

  @override
  String cipEtkin(String etiket, String sayi) {
    return '$etiket, $sayi etkin';
  }

  @override
  String get suzgecler => 'Filtreler';

  @override
  String get suzgecTur => 'Tür';

  @override
  String get suzgecHepsi => 'Hepsi';

  @override
  String get suzgecYalnizCami => 'Yalnızca cami';

  @override
  String get suzgecYalnizMescit => 'Yalnızca mescit';

  @override
  String get suzgecYer => 'Bulunduğu yer';

  @override
  String get suzgecOlanaklar => 'Olanaklar';

  @override
  String get suzgecOlanaklarAciklama =>
      'Seçtiklerinin hepsi olan yerler gösterilir.';

  @override
  String get suzgecGoster => 'Sonuçları göster';

  @override
  String get detayBaslik => 'Mescit bilgileri';

  @override
  String get detayAdres => 'Adres';

  @override
  String get detayNasilBulunur => 'Nasıl bulunur';

  @override
  String get detayBina => 'Bina';

  @override
  String get detayKat => 'Kat';

  @override
  String get detayTarif => 'Tarif';

  @override
  String get detayAciklama => 'Açıklama';

  @override
  String get detayOlanaklar => 'Olanaklar';

  @override
  String get detayOlanakYok => 'Bu kayıt için olanak bilgisi henüz yok.';

  @override
  String get ozellikVar => 'Var';

  @override
  String get ozellikYok => 'Yok';

  @override
  String ozellikDurumu(String etiket, String durum) {
    return '$etiket: $durum';
  }

  @override
  String get hesabim => 'Hesabım';

  @override
  String get profilMisafirAciklama =>
      'Haritayı, aramayı ve mescit bilgilerini giriş yapmadan kullanabilirsin. Yeni mescit önermek ya da hatalı kaydı bildirmek için Google hesabınla bir kez giriş yapman yeterli; bir daha sorulmaz.';

  @override
  String get googleIleGiris => 'Google ile giriş yap';

  @override
  String get girisYapiliyor => 'Giriş yapılıyor…';

  @override
  String get girisKapali => 'Bu sürümde giriş henüz açık değil.';

  @override
  String get girisHatasi => 'Giriş yapılamadı. Lütfen tekrar dene.';

  @override
  String get girisYapildiBilgi =>
      'Giriş yapıldı. Bu telefonda tekrar giriş yapman gerekmeyecek.';

  @override
  String get cikisYap => 'Çıkış yap';

  @override
  String get cikisOnayBaslik => 'Çıkış yapılsın mı?';

  @override
  String get cikisOnayAciklama =>
      'Haritayı kullanmaya devam edebilirsin. Yeniden katkıda bulunmak için tekrar giriş yapman gerekir.';

  @override
  String get vazgec => 'Vazgeç';

  @override
  String get hakkinda => 'Hakkında';

  @override
  String get osmAtfi =>
      'Konumların bir kısmı OpenStreetMap verisinden üretildi. © OpenStreetMap katkıcıları, ODbL lisansıyla.';

  @override
  String get osmLisansi => 'OpenStreetMap lisansını aç';

  @override
  String get baglantiAcilamadi => 'Bağlantı açılamadı.';

  @override
  String get katkiGirisGerekli =>
      'Katkıda bulunmak için Google hesabınla bir kez giriş yap. Haritayı giriş yapmadan kullanmaya devam edebilirsin.';
}
