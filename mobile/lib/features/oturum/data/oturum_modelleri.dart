/// Oturum açmış kullanıcının bilgisi (`/auth/...` ve `/ben` yanıtlarındaki `kullanici`).
class Kullanici {
  const Kullanici({
    required this.id,
    required this.eposta,
    required this.gorunenAd,
    required this.rol,
  });

  final String id;
  final String eposta;
  final String? gorunenAd;

  /// `kullanici` ya da `yonetici`. Yalnızca görünüm için; yetkiyi her zaman sunucu denetler.
  final String rol;

  factory Kullanici.jsondan(Map<String, dynamic> j) => Kullanici(
        id: j['id'] as String,
        eposta: j['eposta'] as String,
        gorunenAd: j['gorunen_ad'] as String?,
        rol: j['rol'] as String,
      );

  Map<String, dynamic> jsona() => {
        'id': id,
        'eposta': eposta,
        'gorunen_ad': gorunenAd,
        'rol': rol,
      };

  @override
  bool operator ==(Object other) =>
      other is Kullanici &&
      other.id == id &&
      other.eposta == eposta &&
      other.gorunenAd == gorunenAd &&
      other.rol == rol;

  @override
  int get hashCode => Object.hash(id, eposta, gorunenAd, rol);
}

/// Sunucunun verdiği kartlar (`/auth/google` ve `/auth/yenile` yanıtı).
class Kartlar {
  const Kartlar({
    required this.erisimKarti,
    required this.erisimSuresi,
    required this.yenilemeKarti,
    required this.kullanici,
  });

  /// Kısa ömürlü (15 dk); isteklerde `Authorization: Bearer` ile gönderilir.
  final String erisimKarti;
  final Duration erisimSuresi;

  /// Uzun ömürlü; yalnızca yeni kart almak için. Her kullanımda yenisi gelir.
  final String yenilemeKarti;
  final Kullanici kullanici;

  factory Kartlar.jsondan(Map<String, dynamic> j) => Kartlar(
        erisimKarti: j['erisim_karti'] as String,
        erisimSuresi: Duration(seconds: j['erisim_karti_suresi_sn'] as int),
        yenilemeKarti: j['yenileme_karti'] as String,
        kullanici: Kullanici.jsondan(j['kullanici'] as Map<String, dynamic>),
      );
}

/// Telefonda saklanan oturum: yalnızca yenileme kartı ve kullanıcı bilgisi.
/// Erişim kartı saklanmaz; uygulama açılınca yenisi alınır.
class SaklananOturum {
  const SaklananOturum({required this.yenilemeKarti, required this.kullanici});

  final String yenilemeKarti;
  final Kullanici kullanici;
}

sealed class OturumDurumu {
  const OturumDurumu();
}

/// Uygulama açılırken saklanan oturum okunuyor.
class OturumYukleniyor extends OturumDurumu {
  const OturumYukleniyor();
}

/// Giriş yapılmamış: harita, arama ve detay serbest; katkı için giriş istenir.
class Misafir extends OturumDurumu {
  const Misafir();
}

class GirisYapildi extends OturumDurumu {
  const GirisYapildi(this.kullanici);

  final Kullanici kullanici;
}
