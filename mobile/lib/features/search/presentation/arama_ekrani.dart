import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/ag/api_istemcisi.dart';
import '../../../core/cografya.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/map/harita_turleri.dart';
import '../../../core/map/tesis_ikonlari.dart';
import '../../../core/theme/tema.dart';
import '../../../core/widgets/temel_bilesenler.dart';
import '../../map/data/konum_deposu.dart';
import '../../map/data/konum_modelleri.dart';

/// Aramada seçilen şey; harita ekranı buna göre kamerayı taşır.
sealed class AramaSecimi {
  const AramaSecimi();
}

class KonumSecimi extends AramaSecimi {
  const KonumSecimi(this.konum);
  final KonumOzeti konum;
}

class BolgeSecimi extends AramaSecimi {
  const BolgeSecimi(this.bolge);
  final Bolge bolge;
}

/// Hızlı arama: yakındaki belli türdeki mescitler (verimizde karşılığı olan türler).
class _HizliArama {
  const _HizliArama(this.etiket, this.ikon, {this.tesisTuru, this.tur});

  final String Function(UygulamaMetinleri m) etiket;
  final IconData ikon;
  final String? tesisTuru;
  final String? tur;
}

const _hizliAramalar = [
  _HizliArama(
    _metro,
    Icons.subway,
    tesisTuru: 'metro_istasyonu',
  ),
  _HizliArama(
    _marmaray,
    Icons.train,
    tesisTuru: 'marmaray_istasyonu',
  ),
  _HizliArama(_mescit, Icons.mosque_outlined, tur: 'mescit'),
];

String _metro(UygulamaMetinleri m) => m.hizliMetro;
String _marmaray(UygulamaMetinleri m) => m.hizliMarmaray;
String _mescit(UygulamaMetinleri m) => m.hizliMescit;

/// Arama ekranı (şartname 5.3): üstte Geri + arama kutusu (otomatik odak) + Temizle.
///
/// - Her tuşta sunucuya gidilmez: yazma bittikten 300 ms sonra aranır.
/// - Arama Türkçe harften bağımsızdır (İ/i, I/ı); dönüşümü sunucu yapar.
/// - Önce semtler (haritayı o bölgeye götürür), sonra camiler ve mescitler gösterilir.
/// - Seçilen şey [AramaSecimi] olarak geri döner.
class AramaEkrani extends ConsumerStatefulWidget {
  const AramaEkrani({super.key, required this.merkez, this.kullaniciKonumu});

  /// Hızlı aramalar bu noktaya yakın olanları getirir (kullanıcı ya da harita ortası).
  final HaritaNoktasi merkez;
  final ({double enlem, double boylam})? kullaniciKonumu;

  static const beklemeSuresi = Duration(milliseconds: 300);
  static const enAzHarf = 2;

  @override
  ConsumerState<AramaEkrani> createState() => _AramaEkraniState();
}

enum _Durum { bos, yukleniyor, sonuc, hata }

class _AramaEkraniState extends ConsumerState<AramaEkrani> {
  final _kutu = TextEditingController();
  Timer? _zamanlayici;
  int _istekNo = 0;

  _Durum _durum = _Durum.bos;
  List<Bolge> _bolgeler = const [];
  List<KonumOzeti> _konumlar = const [];
  bool _kirpildi = false;
  ApiHatasi? _hata;

  /// Hızlı arama sonucu gösteriliyorsa başlığı; serbest aramada boş.
  String? _hizliBaslik;
  Future<void> Function()? _sonIslem;

  @override
  void dispose() {
    _zamanlayici?.cancel();
    _kutu.dispose();
    super.dispose();
  }

  void _yaziDegisti(String metin) {
    _zamanlayici?.cancel();
    final sorgu = metin.trim();
    if (sorgu.length < AramaEkrani.enAzHarf) {
      _istekNo++; // yoldaki yanıtlar artık geçersiz
      setState(_sifirla);
      return;
    }
    _zamanlayici = Timer(AramaEkrani.beklemeSuresi, () => _ara(sorgu));
  }

  void _sifirla() {
    _durum = _Durum.bos;
    _bolgeler = const [];
    _konumlar = const [];
    _kirpildi = false;
    _hata = null;
    _hizliBaslik = null;
  }

  void _temizle() {
    _zamanlayici?.cancel();
    _istekNo++;
    _kutu.clear();
    setState(_sifirla);
  }

  Future<void> _ara(String sorgu) => _calistir(() async {
        final depo = ref.read(konumDeposuSaglayici);
        final sonuclar = await Future.wait([
          depo.bolgeler(sorgu),
          depo.ara(sorgu),
        ]);
        final liste = sonuclar[1] as KonumListesi;
        return (
          bolgeler: [
            // Sınırı bilinmeyen bölgeye götüremeyiz; listede göstermek boşa dokunuş olur
            for (final b in sonuclar[0] as List<Bolge>)
              if (b.sinirKutusu != null) b,
          ],
          konumlar: liste.konumlar,
          kirpildi: liste.kirpildi,
          baslik: null,
        );
      });

  Future<void> _hizliAra(_HizliArama h) {
    _zamanlayici?.cancel();
    _kutu.clear();
    final m = context.metinler;
    return _calistir(() async {
      final liste = await ref.read(konumDeposuSaglayici).yakin(
            enlem: widget.merkez.enlem,
            boylam: widget.merkez.boylam,
            yaricapM: 50000,
            adet: 50,
            tesisTuru: h.tesisTuru,
            suzgec: HaritaSuzgeci(yalnizcaMescit: h.tur == 'mescit'),
          );
      return (
        bolgeler: const <Bolge>[],
        konumlar: liste.konumlar,
        kirpildi: false,
        baslik: m.yakindakiBaslik(h.etiket(m)),
      );
    });
  }

  Future<void> _calistir(
    Future<
                ({
                  List<Bolge> bolgeler,
                  List<KonumOzeti> konumlar,
                  bool kirpildi,
                  String? baslik,
                })>
            Function()
        islem,
  ) async {
    final no = ++_istekNo;
    _sonIslem = () => _calistir(islem);
    setState(() {
      _durum = _Durum.yukleniyor;
      _hata = null;
    });
    try {
      final s = await islem();
      if (!mounted || no != _istekNo) return;
      setState(() {
        _durum = _Durum.sonuc;
        _bolgeler = s.bolgeler;
        _konumlar = s.konumlar;
        _kirpildi = s.kirpildi;
        _hizliBaslik = s.baslik;
      });
    } on ApiHatasi catch (hata) {
      if (!mounted || no != _istekNo) return;
      setState(() {
        _durum = _Durum.hata;
        _hata = hata;
      });
    }
  }

  void _sec(AramaSecimi secim) {
    // Klavye harita görünürken kapanmaya çalışmasın; önce kapatılır
    FocusScope.of(context).unfocus();
    Navigator.of(context).pop(secim);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Renkler.yuzey,
      body: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(
                Bosluk.s,
                Bosluk.s,
                Bosluk.m,
                Bosluk.s,
              ),
              child: Row(
                children: [
                  TextButton.icon(
                    onPressed: () => Navigator.of(context).pop(),
                    icon: const Icon(Icons.arrow_back),
                    label: Text(context.metinler.geri),
                  ),
                  const SizedBox(width: Bosluk.xs),
                  Expanded(child: _kutuAlani()),
                ],
              ),
            ),
            if (_durum == _Durum.yukleniyor)
              const LinearProgressIndicator(minHeight: Boyut.ilerlemeCubugu)
            else
              const SizedBox(height: Boyut.ilerlemeCubugu),
            Expanded(child: _icerik()),
          ],
        ),
      ),
    );
  }

  Widget _kutuAlani() {
    return TextField(
      controller: _kutu,
      autofocus: true,
      textInputAction: TextInputAction.search,
      onChanged: _yaziDegisti,
      onSubmitted: (metin) {
        final sorgu = metin.trim();
        if (sorgu.length < AramaEkrani.enAzHarf) return;
        _zamanlayici?.cancel();
        unawaited(_ara(sorgu));
      },
      decoration: InputDecoration(
        hintText: context.metinler.aramaIpucu,
        prefixIcon: const Icon(Icons.search),
        suffixIcon: ValueListenableBuilder(
          valueListenable: _kutu,
          builder: (context, deger, _) => deger.text.isEmpty
              ? const SizedBox.shrink()
              : TextButton(
                  onPressed: _temizle,
                  child: Text(context.metinler.temizle),
                ),
        ),
        isDense: false,
        constraints: const BoxConstraints(minHeight: Boyut.girisYuksekligi),
        border: const OutlineInputBorder(
          borderRadius: BorderRadius.all(Radius.circular(Yaricap.giris)),
        ),
      ),
    );
  }

  Widget _icerik() {
    final yazi = Theme.of(context).textTheme;
    final hata = _hata;
    if (_durum == _Durum.hata && hata != null) {
      return _Ortali(
        children: [
          const Icon(
            Icons.cloud_off,
            size: Boyut.durumIkonu,
            color: Renkler.metinIkincil,
          ),
          const SizedBox(height: Bosluk.s),
          Text(
            hata.mesaj(context.metinler),
            textAlign: TextAlign.center,
            style: yazi.bodyLarge,
          ),
          const SizedBox(height: Bosluk.m),
          FilledButton(
            onPressed: () => unawaited(_sonIslem?.call()),
            child: Text(context.metinler.tekrarDene),
          ),
        ],
      );
    }
    if (_durum == _Durum.bos ||
        (_durum == _Durum.yukleniyor &&
            _konumlar.isEmpty &&
            _bolgeler.isEmpty)) {
      return _bosHal(yazi);
    }
    if (_durum == _Durum.sonuc && _konumlar.isEmpty && _bolgeler.isEmpty) {
      return _sonucYok(yazi);
    }
    return ListView(
      padding: const EdgeInsets.only(bottom: Bosluk.l),
      children: [
        if (_bolgeler.isNotEmpty) ...[
          _Baslik(context.metinler.bolgelerBaslik),
          for (final b in _bolgeler)
            _SonucSatiri(
              ikon: b.tur == 'il' ? Icons.location_city : Icons.map_outlined,
              baslik: b.ad,
              altBaslik: b.tur == 'il'
                  ? context.metinler.ilEtiketi
                  : (b.il == null
                      ? context.metinler.ilce
                      : context.metinler.ilceVeIl(b.il!)),
              onTap: () => _sec(BolgeSecimi(b)),
            ),
        ],
        if (_konumlar.isNotEmpty) ...[
          _Baslik(_hizliBaslik ?? context.metinler.mescitlerBaslik),
          for (final k in _konumlar)
            _SonucSatiri(
              ikon: tesisIkonu(k.tesisTuru),
              baslik: k.ad,
              altBaslik: [
                k.binaAdi ?? context.metinler.turEtiketi(k.ibadetYeriTuru),
                k.ilce,
              ].join(' · '),
              sag: _mesafe(k),
              onTap: () => _sec(KonumSecimi(k)),
            ),
        ],
        if (_kirpildi)
          Padding(
            padding: const EdgeInsets.all(Bosluk.m),
            child: Text(context.metinler.aramaKirpildi, style: yazi.bodySmall),
          ),
      ],
    );
  }

  String? _mesafe(KonumOzeti k) {
    final u = widget.kullaniciKonumu;
    if (u == null) return null;
    return mesafeMetni(
      mesafeM(u.enlem, u.boylam, k.enlem, k.boylam),
      context.metinler,
    );
  }

  Widget _bosHal(TextTheme yazi) {
    return ListView(
      padding: const EdgeInsets.all(Bosluk.m),
      children: [
        Text(context.metinler.aramaEnAz, style: yazi.bodyLarge),
        const SizedBox(height: Bosluk.l),
        Text(context.metinler.hizliBaslik, style: yazi.titleMedium),
        const SizedBox(height: Bosluk.s),
        Wrap(
          spacing: Bosluk.s,
          runSpacing: Bosluk.s,
          children: [
            for (final h in _hizliAramalar)
              HizliSuzgecCipi(
                etiket: h.etiket(context.metinler),
                ikon: h.ikon,
                secili: false,
                onChanged: (_) => unawaited(_hizliAra(h)),
              ),
          ],
        ),
      ],
    );
  }

  Widget _sonucYok(TextTheme yazi) {
    final hizli = _hizliBaslik != null;
    return _Ortali(
      children: [
        Text(
          hizli
              ? context.metinler.yakindaSonucYok
              : context.metinler.sonucYok(_kutu.text.trim()),
          textAlign: TextAlign.center,
          style: yazi.titleMedium,
        ),
        if (!hizli) ...[
          const SizedBox(height: Bosluk.s),
          Text(
            context.metinler.sonucYokOneri,
            textAlign: TextAlign.center,
            style: yazi.bodyLarge,
          ),
          const SizedBox(height: Bosluk.m),
          OutlinedButton.icon(
            // Ekleme akışı Faz 5'te; şimdilik Bildir menüsündeki gibi haber verilir
            onPressed: () => ScaffoldMessenger.of(context)
              ..hideCurrentSnackBar()
              ..showSnackBar(
                SnackBar(content: Text(context.metinler.katkiYakinda)),
              ),
            icon: const Icon(Icons.add_location_alt_outlined),
            label: Text(context.metinler.katkiYeniMescit),
          ),
        ],
      ],
    );
  }
}

class _Ortali extends StatelessWidget {
  const _Ortali({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(Bosluk.l),
        child: Column(mainAxisSize: MainAxisSize.min, children: children),
      ),
    );
  }
}

class _Baslik extends StatelessWidget {
  const _Baslik(this.metin);

  final String metin;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      header: true,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(
          Bosluk.m,
          Bosluk.m,
          Bosluk.m,
          Bosluk.xs,
        ),
        child: Text(metin, style: Theme.of(context).textTheme.titleMedium),
      ),
    );
  }
}

class _SonucSatiri extends StatelessWidget {
  const _SonucSatiri({
    required this.ikon,
    required this.baslik,
    required this.altBaslik,
    required this.onTap,
    this.sag,
  });

  final IconData ikon;
  final String baslik;
  final String altBaslik;
  final String? sag;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    final sag = this.sag;
    return Semantics(
      button: true,
      label: [baslik, altBaslik, if (sag != null) sag].join(', '),
      onTap: onTap,
      excludeSemantics: true,
      child: InkWell(
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: Boyut.listeSatiri),
          child: Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: Bosluk.m,
              vertical: Bosluk.s,
            ),
            child: Row(
              children: [
                Icon(ikon, color: Renkler.birincil),
                const SizedBox(width: Bosluk.m),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        baslik,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                        style: yazi.bodyLarge
                            ?.copyWith(fontWeight: FontWeight.w600),
                      ),
                      Text(
                        altBaslik,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: yazi.bodySmall,
                      ),
                    ],
                  ),
                ),
                if (sag != null) ...[
                  const SizedBox(width: Bosluk.s),
                  Text(sag, style: yazi.bodyMedium),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
