import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/ag/api_istemcisi.dart';
import '../../../core/cografya.dart';
import '../../../core/durum/kayit_durumu.dart';
import '../../../core/konum/cihaz_konumu.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/map/harita_saglayici.dart';
import '../../../core/map/harita_turleri.dart';
import '../../../core/map/igne_resmi.dart';
import '../../../core/map/kumeleme.dart';
import '../../../core/map/tesis_ikonlari.dart';
import '../../../core/theme/tema.dart';
import '../../../core/widgets/temel_bilesenler.dart';
import '../data/konum_deposu.dart';
import '../data/konum_modelleri.dart';
import '../../search/presentation/arama_ekrani.dart';
import '../../detail/presentation/detay_ekrani.dart';
import 'mescit_karti.dart';
import 'suzgec_paneli.dart';
import 'yol_tarifi.dart';

/// Backend'in kabul ettiği en büyük görünür alan köşegeni (bkz. docs/api.md).
const _enBuyukKosegenM = 50000.0;

/// Ana harita ekranı: tam ekran harita, üstte arama + hızlı süzgeçler, altta kart şeridi.
class HaritaEkrani extends ConsumerStatefulWidget {
  const HaritaEkrani({super.key});

  @override
  ConsumerState<HaritaEkrani> createState() => _HaritaEkraniState();
}

class _HaritaEkraniState extends ConsumerState<HaritaEkrani> {
  final _sayfa = PageController(viewportFraction: Boyut.kartGenislikOrani);
  HaritaDenetleyicisi? _denetleyici;
  IgneResimleri? _resimler;

  KonumIzni? _izin;
  ({double enlem, double boylam})? _kullanici;
  bool _konumAliniyor = false;

  HaritaSuzgeci _suzgec = const HaritaSuzgeci();
  List<KonumOzeti> _konumlar = const [];
  List<HaritaIsaretcisi> _isaretciler = const [];
  String? _seciliId;
  double _yakinlik = VarsayilanHarita.yakinlik;
  bool _yukleniyor = false;
  bool _kirpildi = false;
  bool _alanCokBuyuk = false;
  ApiHatasi? _hata;

  /// Eski isteklerin yanıtı yenisinin üstüne yazılmasın diye sayaç
  int _istekNo = 0;

  /// Kart şeridini kod kaydırırken sayfa değişikliği olayını yok sayar
  bool _sayfaKodlaKayiyor = false;

  /// Kart şeridini şu an kullanıcı parmağıyla mı kaydırıyor? Harita yalnızca o zaman seçilen
  /// mescide gider. Yeni veri gelince liste değişir ve şerit kendiliğinden başka sayfaya
  /// geçebilir; bu durumda harita yerinde kalmalı (kullanıcı başka yere bakıyor olabilir).
  bool _kullaniciKaydiriyor = false;

  /// Son çizimdeki üst bindirme ve kart şeridi yüksekliği (aramada bölgeyi sığdırmak için).
  double _ustBindirme = 0;
  double _kartAlani = 0;

  @override
  void initState() {
    super.initState();
    unawaited(_konumuBaslat());
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _resimler ??=
        IgneResimleri(pikselOrani: MediaQuery.devicePixelRatioOf(context));
  }

  @override
  void dispose() {
    _sayfa.dispose();
    super.dispose();
  }

  // --- Konum ---

  Future<void> _konumuBaslat() async {
    final cihaz = ref.read(cihazKonumuSaglayici);
    final izin = await cihaz.izin(iste: true);
    if (!mounted) return;
    setState(() => _izin = izin);
    if (izin == KonumIzni.verildi) await _konumaGit();
  }

  Future<void> _konumaGit() async {
    setState(() => _konumAliniyor = true);
    final konum = await ref.read(cihazKonumuSaglayici).konum();
    if (!mounted) return;
    setState(() {
      _konumAliniyor = false;
      if (konum != null) _kullanici = konum;
    });
    if (konum != null) {
      // Konum yeniyse en yakın kayıt yeniden seçilir (K3)
      _seciliId = null;
      await _denetleyici?.git(
        HaritaNoktasi(konum.enlem, konum.boylam),
        yakinlik: VarsayilanHarita.konumYakinligi,
      );
    }
  }

  Future<void> _konumDugmesi() async {
    if (_izin == KonumIzni.verildi) return _konumaGit();
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => _IzinPaneli(
        izin: _izin,
        onIzinVer: () async {
          Navigator.of(context).pop();
          final cihaz = ref.read(cihazKonumuSaglayici);
          switch (_izin) {
            case KonumIzni.kaliciReddedildi:
              await cihaz.uygulamaAyarlariniAc();
            case KonumIzni.servisKapali:
              await cihaz.konumAyarlariniAc();
            default:
              final yeni = await cihaz.izin(iste: true);
              if (!mounted) return;
              setState(() => _izin = yeni);
              if (yeni == KonumIzni.verildi) await _konumaGit();
          }
        },
      ),
    );
  }

  // --- Veri ---

  Future<void> _yukle() async {
    final d = _denetleyici;
    if (d == null) return;
    final no = ++_istekNo;
    final sinir = await d.gorunenAlan();
    final yakinlik = await d.yakinlik();
    final kosegen = mesafeM(sinir.guney, sinir.bati, sinir.kuzey, sinir.dogu);
    if (!mounted || no != _istekNo) return;
    if (kosegen > _enBuyukKosegenM) {
      setState(() {
        _yakinlik = yakinlik;
        _alanCokBuyuk = true;
        _hata = null;
        _konumlar = const [];
        _isaretciler = const [];
      });
      return;
    }
    setState(() {
      _yukleniyor = true;
      _alanCokBuyuk = false;
      _yakinlik = yakinlik;
    });
    try {
      final liste = await ref.read(konumDeposuSaglayici).alan(
            bati: sinir.bati,
            guney: sinir.guney,
            dogu: sinir.dogu,
            kuzey: sinir.kuzey,
            suzgec: _suzgec,
          );
      if (!mounted || no != _istekNo) return;
      final sirali = _sirala(liste.konumlar);
      final secili = sirali.any((k) => k.id == _seciliId)
          ? _seciliId
          : (sirali.isEmpty ? null : sirali.first.id);
      setState(() {
        _yukleniyor = false;
        _hata = null;
        _kirpildi = liste.kirpildi;
        _konumlar = sirali;
        _seciliId = secili;
      });
      _kartaKaydir();
      await _isaretcileriKur();
    } on ApiHatasi catch (hata) {
      if (!mounted || no != _istekNo) return;
      setState(() {
        _yukleniyor = false;
        _hata = hata;
      });
    }
  }

  /// Konum varsa yakından uzağa; yoksa ada göre (şartname: konumsuz liste ada göre sıralanır).
  List<KonumOzeti> _sirala(List<KonumOzeti> liste) {
    final k = _kullanici;
    final kopya = [...liste];
    if (k == null) {
      kopya.sort((a, b) => a.ad.compareTo(b.ad));
    } else {
      double uzaklik(KonumOzeti x) =>
          mesafeM(k.enlem, k.boylam, x.enlem, x.boylam);
      kopya.sort((a, b) => uzaklik(a).compareTo(uzaklik(b)));
    }
    return kopya;
  }

  Future<void> _isaretcileriKur() async {
    final resimler = _resimler;
    if (resimler == null) return;
    final kumeler = kumele(
      [
        for (final k in _konumlar)
          KumeNoktasi(kimlik: k.id, enlem: k.enlem, boylam: k.boylam, veri: k),
      ],
      _yakinlik,
      // İğne kutusu + 8 dp boşluk: iğneler üst üste binmez
      cakismaKutusu: const Size(
        Boyut.igneGenisligi + Boyut.hedefArasiBosluk,
        Boyut.igneYuksekligi + Boyut.hedefArasiBosluk,
      ),
      seciliKimlik: _seciliId,
    );
    // Resim çizimi beklenirken bağlam kullanılmaz; metinler baştan alınır
    final m = context.metinler;
    final isaretciler = <HaritaIsaretcisi>[];
    for (final kume in kumeler) {
      if (kume.tekli) {
        final k = kume.uyeler.first.veri;
        final secili = k.id == _seciliId;
        isaretciler.add(
          HaritaIsaretcisi(
            kimlik: k.id,
            nokta: HaritaNoktasi(k.enlem, k.boylam),
            resim: await resimler.igne(
              k.durum,
              secili: secili,
              ikon: tesisIkonu(k.tesisTuru),
            ),
            boyut: IgneResimleri.igneBoyutu(secili: secili),
            capa: const Offset(0.5, 1),
            katman: secili ? 2 : 1,
            erisimEtiketi: '${k.ad}, ${durumEtiketi(k.durum, m)}',
            onTap: () => _sec(k.id, kartiKaydir: true),
          ),
        );
      } else {
        final merkez = HaritaNoktasi(kume.enlem, kume.boylam);
        isaretciler.add(
          HaritaIsaretcisi(
            kimlik: 'kume-${kume.uyeler.first.kimlik}',
            nokta: merkez,
            resim: await resimler.kume(kume.uyeler.length),
            boyut: IgneResimleri.kumeBoyutu,
            capa: const Offset(0.5, 0.5),
            erisimEtiketi: m.kumeErisim('${kume.uyeler.length}'),
            onTap: () => _denetleyici?.git(merkez, yakinlik: _yakinlik + 1),
          ),
        );
      }
    }
    if (!mounted) return;
    setState(() => _isaretciler = isaretciler);
  }

  // --- Seçim ve kart şeridi ---

  void _sec(String id, {bool kartiKaydir = false, bool haritayiTasi = false}) {
    if (id == _seciliId && !haritayiTasi) return;
    setState(() => _seciliId = id);
    if (kartiKaydir) _kartaKaydir(animasyonlu: true);
    unawaited(_isaretcileriKur());
    if (haritayiTasi) {
      final k = _konumlar.firstWhere((x) => x.id == id);
      unawaited(_denetleyici?.git(HaritaNoktasi(k.enlem, k.boylam)));
    }
  }

  void _kartaKaydir({bool animasyonlu = false}) {
    final sira = _konumlar.indexWhere((k) => k.id == _seciliId);
    if (sira < 0 || !_sayfa.hasClients || _sayfa.page?.round() == sira) return;
    _sayfaKodlaKayiyor = true;
    final bitti = animasyonlu && !MediaQuery.disableAnimationsOf(context)
        ? _sayfa.animateToPage(
            sira,
            duration: const Duration(milliseconds: 250),
            curve: Curves.easeOut,
          )
        : Future<void>.sync(() => _sayfa.jumpToPage(sira));
    unawaited(bitti.whenComplete(() => _sayfaKodlaKayiyor = false));
  }

  Future<void> _yolTarifi(KonumOzeti k) async {
    final acildi = await yolTarifiAc(k, _kullanici);
    if (!acildi && mounted) _bildir(context.metinler.yolTarifiAcilamadi);
  }

  // --- Arama ---

  /// Arama ekranını haritanın üstünde (alt menü dahil tam ekran) açar; seçilen mescide
  /// yakınlaşır ya da seçilen semti ekrana sığdırır.
  Future<void> _aramayiAc() async {
    final d = _denetleyici;
    final k = _kullanici;
    var merkez = VarsayilanHarita.merkez;
    if (k != null) {
      merkez = HaritaNoktasi(k.enlem, k.boylam);
    } else if (d != null) {
      final a = await d.gorunenAlan();
      merkez = HaritaNoktasi((a.guney + a.kuzey) / 2, (a.bati + a.dogu) / 2);
    }
    if (!mounted) return;
    final secim = await Navigator.of(context, rootNavigator: true).push(
      MaterialPageRoute<AramaSecimi>(
        builder: (_) => AramaEkrani(merkez: merkez, kullaniciKonumu: k),
      ),
    );
    if (!mounted || secim == null || d == null) return;
    switch (secim) {
      case KonumSecimi(:final konum):
        // Kamera durunca yeni alan yüklenir; seçim korunur ve kart şeridi ona kayar
        setState(() => _seciliId = konum.id);
        await d.git(
          HaritaNoktasi(konum.enlem, konum.boylam),
          yakinlik: VarsayilanHarita.aramaYakinligi,
        );
      case BolgeSecimi(:final bolge):
        final alan = bolge.sinirKutusu;
        final kutu = context.size;
        if (alan == null || kutu == null) return;
        // Görünen harita: üstteki arama/çipler ve alttaki kart şeridi düşülür
        final ekran = Size(
          kutu.width,
          kutu.height - _ustBindirme - _kartAlani,
        );
        await d.git(
          HaritaNoktasi(
            (alan.guney + alan.kuzey) / 2,
            (alan.bati + alan.dogu) / 2,
          ),
          yakinlik: alanaSigdir(
            bati: alan.bati,
            guney: alan.guney,
            dogu: alan.dogu,
            kuzey: alan.kuzey,
            ekran: ekran,
          ),
        );
    }
  }

  void _bildir(String mesaj) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(mesaj)));
  }

  Future<void> _filtreleriAc() async {
    final yeni = await suzgecPaneliniAc(context, _suzgec);
    if (yeni != null && mounted && yeni != _suzgec) _suzgeciDegistir(yeni);
  }

  void _suzgeciDegistir(HaritaSuzgeci yeni) {
    setState(() => _suzgec = yeni);
    unawaited(_yukle());
  }

  // --- Görünüm ---

  @override
  Widget build(BuildContext context) {
    final haritaOlustur = ref.watch(haritaOlusturucuSaglayici);
    final ust = MediaQuery.paddingOf(context).top;
    final kartYuksekligi = MescitKartOgesi.yukseklik(context);
    // Üst bindirme ≈ arama (48) + çipler (48) + boşluklar; alt ≈ kart şeridi + sayaç
    final ustBindirme = ust +
        Bosluk.s +
        Boyut.girisYuksekligi +
        Bosluk.s +
        Boyut.cipYuksekligi +
        Bosluk.s;
    _ustBindirme = ustBindirme;
    _kartAlani = kartYuksekligi + Boyut.sayacAlani;
    final altBindirme =
        _konumlar.isEmpty ? 0.0 : kartYuksekligi + Boyut.sayacAlani;

    return Scaffold(
      // Harita klavyeyle küçülmez: arama ekranında klavye açıkken alttaki harita da
      // küçülüyor, seçilen semt bu küçük alana göre sığdırılıp çok uzaklaşıyordu.
      resizeToAvoidBottomInset: false,
      body: Stack(
        children: [
          Positioned.fill(
            child: haritaOlustur(
              HaritaParametreleri(
                baslangic: VarsayilanHarita.merkez,
                baslangicYakinligi: VarsayilanHarita.yakinlik,
                isaretciler: _isaretciler,
                kullaniciKonumunuGoster: _izin == KonumIzni.verildi,
                dolgu: EdgeInsets.only(top: ustBindirme, bottom: altBindirme),
                onHazir: (d) {
                  _denetleyici = d;
                  final k = _kullanici;
                  if (k != null) {
                    unawaited(
                      d.git(
                        HaritaNoktasi(k.enlem, k.boylam),
                        yakinlik: VarsayilanHarita.konumYakinligi,
                      ),
                    );
                  } else {
                    unawaited(_yukle());
                  }
                },
                onKameraDurdu: () => unawaited(_yukle()),
              ),
            ),
          ),
          Positioned(
            top: ust + Bosluk.s,
            left: 0,
            right: 0,
            child: _UstAlan(
              suzgec: _suzgec,
              yukleniyor: _yukleniyor,
              onSuzgec: _suzgeciDegistir,
              onFiltreler: () => unawaited(_filtreleriAc()),
              onArama: () => unawaited(_aramayiAc()),
              uyari: _uyariKarti(),
            ),
          ),
          Positioned(
            left: 0,
            right: 0,
            bottom: Bosluk.s,
            child: _AltAlan(
              konumDugmesi: EtiketliYuzenDugme(
                ikon: Icons.my_location,
                etiket: _konumAliniyor
                    ? context.metinler.konumAliniyor
                    : context.metinler.konumum,
                yukleniyor: _konumAliniyor,
                onPressed: _konumAliniyor ? null : _konumDugmesi,
              ),
              icerik: _altIcerik(kartYuksekligi),
            ),
          ),
        ],
      ),
    );
  }

  Widget? _uyariKarti() {
    final hata = _hata;
    if (hata != null) {
      return _BilgiKarti(
        ikon: Icons.cloud_off_outlined,
        metin: hata.mesaj(context.metinler),
        eylem: context.metinler.tekrarDene,
        onEylem: () => unawaited(_yukle()),
      );
    }
    if (_alanCokBuyuk) {
      return _BilgiKarti(
        ikon: Icons.zoom_in,
        metin: context.metinler.yakinlastir,
      );
    }
    if (_kirpildi) {
      return _BilgiKarti(
        ikon: Icons.zoom_in,
        metin: context.metinler.cokFazlaSonuc,
      );
    }
    return null;
  }

  Widget? _altIcerik(double kartYuksekligi) {
    if (_konumlar.isNotEmpty) {
      final sira = _konumlar.indexWhere((k) => k.id == _seciliId);
      return Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Semantics(
            liveRegion: true,
            child: _Sayac(
              metin: context.metinler
                  .sayac('${sira < 0 ? 1 : sira + 1}', '${_konumlar.length}'),
            ),
          ),
          const SizedBox(height: Bosluk.xs),
          SizedBox(
            height: kartYuksekligi,
            child: NotificationListener<ScrollNotification>(
              onNotification: (bildirim) {
                if (bildirim is ScrollStartNotification) {
                  _kullaniciKaydiriyor = bildirim.dragDetails != null;
                } else if (bildirim is ScrollEndNotification) {
                  _kullaniciKaydiriyor = false;
                }
                return false;
              },
              child: PageView.builder(
                controller: _sayfa,
                itemCount: _konumlar.length,
                onPageChanged: (i) {
                  if (_sayfaKodlaKayiyor) return;
                  _sec(_konumlar[i].id, haritayiTasi: _kullaniciKaydiriyor);
                },
                itemBuilder: (context, i) => Padding(
                  padding: const EdgeInsets.symmetric(horizontal: Bosluk.xs),
                  child: MescitKartOgesi(
                    konum: _konumlar[i],
                    secili: _konumlar[i].id == _seciliId,
                    kullaniciKonumu: _kullanici,
                    onYolTarifi: () => unawaited(_yolTarifi(_konumlar[i])),
                    onDetay: () => unawaited(
                      detayiAc(context, _konumlar[i], _kullanici),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      );
    }
    if (_yukleniyor || _hata != null || _alanCokBuyuk || _denetleyici == null) {
      return null;
    }
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
      child: MescitKarti(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              _suzgec.bos
                  ? context.metinler.bosSuzgecsiz
                  : context.metinler.bosSuzgecli,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: Bosluk.xs),
            Text(
              context.metinler.bosAciklama,
              style: Theme.of(context).textTheme.bodySmall,
            ),
            if (!_suzgec.bos) ...[
              const SizedBox(height: Bosluk.sm),
              OutlinedButton(
                onPressed: () => _suzgeciDegistir(const HaritaSuzgeci()),
                child: Text(context.metinler.suzgecleriTemizle),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _UstAlan extends StatelessWidget {
  const _UstAlan({
    required this.suzgec,
    required this.yukleniyor,
    required this.onSuzgec,
    required this.onFiltreler,
    required this.onArama,
    required this.uyari,
  });

  final HaritaSuzgeci suzgec;
  final bool yukleniyor;
  final ValueChanged<HaritaSuzgeci> onSuzgec;
  final VoidCallback onFiltreler;
  final VoidCallback onArama;
  final Widget? uyari;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
          child: _AramaKutusu(onTap: onArama, yukleniyor: yukleniyor),
        ),
        const SizedBox(height: Bosluk.s),
        // Sağ kenardaki solma, çiplerin yana kaydırılabildiğini gösterir (şartname md. 5)
        ShaderMask(
          shaderCallback: (alan) => const LinearGradient(
            colors: [Colors.white, Colors.white, Colors.transparent],
            stops: [0, 0.88, 1],
          ).createShader(alan),
          blendMode: BlendMode.dstIn,
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.fromLTRB(Bosluk.m, 0, Bosluk.xl, 0),
            child: Row(
              children: [
                EtiketliYuzenDugme(
                  ikon: Icons.tune,
                  etiket: context.metinler.suzgecler,
                  rozetSayisi: suzgec.etkinSayisi,
                  onPressed: onFiltreler,
                ),
                const SizedBox(width: Bosluk.s),
                HizliSuzgecCipi(
                  etiket: context.metinler.suzgecKadinlar,
                  ikon: Icons.woman_outlined,
                  secili: suzgec.kadinlarBolumu,
                  onChanged: (v) => onSuzgec(
                    suzgec.ozellikle(
                      HaritaSuzgeci.kadinlarBolumuAnahtari,
                      secili: v,
                    ),
                  ),
                ),
                const SizedBox(width: Bosluk.s),
                HizliSuzgecCipi(
                  etiket: context.metinler.suzgecEngelli,
                  ikon: Icons.accessible,
                  secili: suzgec.engelliGirisi,
                  onChanged: (v) => onSuzgec(
                    suzgec.ozellikle(
                      HaritaSuzgeci.engelliGirisiAnahtari,
                      secili: v,
                    ),
                  ),
                ),
                const SizedBox(width: Bosluk.s),
                HizliSuzgecCipi(
                  etiket: context.metinler.suzgecMescit,
                  ikon: Icons.mosque_outlined,
                  secili: suzgec.yalnizcaMescit,
                  onChanged: (v) => onSuzgec(suzgec.turle(v ? 'mescit' : null)),
                ),
              ],
            ),
          ),
        ),
        if (uyari != null)
          Padding(
            padding: const EdgeInsets.fromLTRB(Bosluk.m, Bosluk.s, Bosluk.m, 0),
            child: uyari,
          ),
      ],
    );
  }
}

class _AramaKutusu extends StatelessWidget {
  const _AramaKutusu({required this.onTap, required this.yukleniyor});

  final VoidCallback onTap;
  final bool yukleniyor;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      button: true,
      label: context.metinler.aramaIpucu,
      onTap: onTap,
      excludeSemantics: true,
      child: Material(
        color: Renkler.yuzey,
        shape: const StadiumBorder(side: BorderSide(color: Renkler.ayirici)),
        elevation: Golgeler.yuzenYukselti,
        shadowColor: Renkler.metinBirincil.withValues(alpha: 0.35),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: SizedBox(
            height: Boyut.girisYuksekligi,
            child: Row(
              children: [
                const SizedBox(width: Bosluk.m),
                const Icon(Icons.search, color: Renkler.metinIkincil),
                const SizedBox(width: Bosluk.sm),
                Expanded(
                  child: Text(
                    context.metinler.aramaIpucu,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context)
                        .textTheme
                        .bodyMedium
                        ?.copyWith(color: Renkler.metinIkincil),
                  ),
                ),
                if (yukleniyor)
                  const Padding(
                    padding: EdgeInsets.only(right: Bosluk.m),
                    child: SizedBox.square(
                      dimension: Boyut.ikon,
                      child:
                          CircularProgressIndicator(strokeWidth: Cizgi.kalin),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _AltAlan extends StatelessWidget {
  const _AltAlan({required this.konumDugmesi, required this.icerik});

  final Widget konumDugmesi;
  final Widget? icerik;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        Align(
          alignment: Alignment.centerRight,
          child: Padding(
            padding: const EdgeInsets.only(right: Bosluk.m, bottom: Bosluk.s),
            child: konumDugmesi,
          ),
        ),
        if (icerik != null) icerik!,
      ],
    );
  }
}

class _Sayac extends StatelessWidget {
  const _Sayac({required this.metin});

  final String metin;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Container(
        padding: const EdgeInsets.symmetric(
          horizontal: Bosluk.sm,
          vertical: Bosluk.xxs,
        ),
        decoration: ShapeDecoration(
          color: Renkler.metinBirincil.withValues(alpha: 0.85),
          shape: const StadiumBorder(),
        ),
        child: Text(
          metin,
          style: const TextStyle(
            color: Renkler.yuzey,
            fontSize: YaziOlcegi.aciklama,
            fontWeight: YaziOlcegi.kritikAgirlik,
          ),
        ),
      ),
    );
  }
}

class _BilgiKarti extends StatelessWidget {
  const _BilgiKarti({
    required this.ikon,
    required this.metin,
    this.eylem,
    this.onEylem,
  });

  final IconData ikon;
  final String metin;
  final String? eylem;
  final VoidCallback? onEylem;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      child: Material(
        color: Renkler.yuzey,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(Yaricap.giris),
        ),
        elevation: Golgeler.yuzenYukselti,
        shadowColor: Renkler.metinBirincil.withValues(alpha: 0.35),
        child: Padding(
          padding: const EdgeInsets.symmetric(
            horizontal: Bosluk.sm,
            vertical: Bosluk.xs,
          ),
          child: Row(
            children: [
              Icon(ikon, size: Boyut.ikon, color: Renkler.metinIkincil),
              const SizedBox(width: Bosluk.s),
              Expanded(
                child: Text(
                  metin,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
              if (eylem != null)
                TextButton(onPressed: onEylem, child: Text(eylem!)),
            ],
          ),
        ),
      ),
    );
  }
}

class _IzinPaneli extends StatelessWidget {
  const _IzinPaneli({required this.izin, required this.onIzinVer});

  final KonumIzni? izin;
  final VoidCallback onIzinVer;

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    final (aciklama, eylem) = switch (izin) {
      KonumIzni.kaliciReddedildi => (
          context.metinler.izinKaliciRed,
          context.metinler.ayarlariAc
        ),
      KonumIzni.servisKapali => (
          context.metinler.konumServisiKapali,
          context.metinler.konumuAc
        ),
      _ => (context.metinler.izinAciklama, context.metinler.izinVer),
    };
    return Padding(
      padding: const EdgeInsets.fromLTRB(Bosluk.l, 0, Bosluk.l, Bosluk.l),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(context.metinler.izinBaslik, style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          Text(aciklama, style: yazi.bodyMedium),
          const SizedBox(height: Bosluk.l),
          FilledButton(onPressed: onIzinVer, child: Text(eylem)),
          const SizedBox(height: Bosluk.s),
          OutlinedButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(context.metinler.simdilikDegil),
          ),
        ],
      ),
    );
  }
}
