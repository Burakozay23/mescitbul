// Faz 5A: mescit detay ekranı ve filtre paneli (sahte depo ile).

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/map/harita_saglayici.dart';
import 'package:mescitbul/core/konum/cihaz_konumu.dart';
import 'package:mescitbul/core/theme/tema.dart';
import 'package:mescitbul/core/widgets/temel_bilesenler.dart';
import 'package:mescitbul/features/detail/presentation/detay_ekrani.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';
import 'package:mescitbul/features/map/presentation/harita_ekrani.dart';
import 'package:mescitbul/features/map/presentation/suzgec_paneli.dart';

import 'sahteler.dart';

final _m = lookupUygulamaMetinleri(uygulamaDili);

final _cami = ornekKonum('k1', 'Deneme Camii', 40.9001, 29.2001);

KonumDetayi _detay({String? kat, String? tarif}) => KonumDetayi(
      ozet: _cami,
      il: 'İstanbul',
      adres: 'Deneme Mahallesi Cami Sokak No: 1 Pendik / İstanbul',
      kat: kat,
      tarif: tarif,
      ozellikDegerleri: const [
        OzellikDegeri(
          anahtar: 'kadinlar_bolumu',
          etiket: 'Kadınlar için namaz alanı',
          veriTipi: 'evet_hayir',
          deger: true,
        ),
        OzellikDegeri(
          anahtar: 'engelli_tuvaleti',
          etiket: 'Engelliler için tuvalet',
          veriTipi: 'evet_hayir',
          deger: false,
        ),
      ],
    );

Widget _uygulama(SahteKonumDeposu depo, Widget ekran, {double yazi = 1}) {
  return ProviderScope(
    overrides: [
      konumDeposuSaglayici.overrideWithValue(depo),
      haritaOlusturucuSaglayici.overrideWithValue(
        sahteHarita(SahteDenetleyici()),
      ),
      cihazKonumuSaglayici.overrideWithValue(SahteCihazKonumu()),
    ],
    child: MaterialApp(
      theme: Tema.acik(),
      locale: uygulamaDili,
      supportedLocales: UygulamaMetinleri.supportedLocales,
      localizationsDelegates: uygulamaCeviriTemsilcileri,
      builder: (context, child) => MediaQuery(
        data: MediaQuery.of(context).copyWith(
          textScaler: TextScaler.linear(yazi),
        ),
        child: child!,
      ),
      home: ekran,
    ),
  );
}

Future<void> _bekle(WidgetTester tester) async {
  for (var i = 0; i < 5; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

void main() {
  group('detay ekranı', () {
    testWidgets(
        'kart bilgisi hemen, adres/kat/tarif/olanaklar yanıt gelince görünür',
        (tester) async {
      final depo = SahteKonumDeposu()
        ..detayYaniti = _detay(kat: '-1', tarif: 'Otopark katında');
      await tester.pumpWidget(
        _uygulama(
          depo,
          DetayEkrani(
            ozet: _cami,
            kullaniciKonumu: (enlem: 40.9, boylam: 29.2),
          ),
        ),
      );

      expect(find.text('Deneme Camii'), findsOneWidget);
      expect(find.text(_m.durumDogrulandi), findsOneWidget);
      expect(find.text(_m.yolTarifi), findsOneWidget);
      await _bekle(tester);

      expect(depo.istenenDetaylar, ['k1']);
      expect(find.text(_m.detayAdres), findsOneWidget);
      expect(find.textContaining('Cami Sokak No: 1'), findsOneWidget);
      expect(
        find.textContaining('Otopark katında', findRichText: true),
        findsOneWidget,
      );
      expect(find.text('Kadınlar için namaz alanı'), findsOneWidget);
      // Var/Yok yazıyla da söylenir (yalnızca ikonla değil)
      expect(find.text(_m.ozellikVar), findsOneWidget);
      expect(find.text(_m.ozellikYok), findsOneWidget);
      await tester.scrollUntilVisible(
        find.text(_m.katkiHataliKayit),
        200,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.text(_m.katkiHataliKayit), findsOneWidget);
    });

    testWidgets('olanak bilgisi yoksa bunu söyler; kat/tarif yoksa bölüm yok',
        (tester) async {
      final depo = SahteKonumDeposu()
        ..detayYaniti = KonumDetayi(ozet: _cami, il: 'İstanbul');
      await tester.pumpWidget(_uygulama(depo, DetayEkrani(ozet: _cami)));
      await _bekle(tester);

      expect(find.text(_m.detayOlanakYok), findsOneWidget);
      expect(find.text(_m.detayNasilBulunur), findsNothing);
      expect(find.text(_m.mesafeIcinIzin), findsOneWidget); // konum izni yok
    });

    testWidgets('ağ hatasında mesaj ve Tekrar dene yeniden ister',
        (tester) async {
      final depo = SahteKonumDeposu()
        ..detayHatasi = const ApiHatasi('BAGLANTI_YOK');
      await tester.pumpWidget(_uygulama(depo, DetayEkrani(ozet: _cami)));
      await _bekle(tester);
      expect(find.text(_m.hataBaglantiYok), findsOneWidget);

      depo
        ..detayHatasi = null
        ..detayYaniti = _detay();
      await tester.tap(find.text(_m.tekrarDene));
      await _bekle(tester);
      expect(depo.istenenDetaylar, ['k1', 'k1']);
      expect(find.text(_m.detayAdres), findsOneWidget);
    });

    testWidgets('%200 yazı ölçeğinde taşma yok', (tester) async {
      final depo = SahteKonumDeposu()
        ..detayYaniti = _detay(kat: '-1', tarif: 'Otopark katında');
      await tester.pumpWidget(
        _uygulama(
          depo,
          DetayEkrani(
            ozet: _cami,
            kullaniciKonumu: (enlem: 40.9, boylam: 29.2),
          ),
          yazi: 2,
        ),
      );
      await _bekle(tester);
      expect(tester.takeException(), isNull);
    });

    testWidgets('haritadaki kartta Detay detay ekranını açar', (tester) async {
      final depo = SahteKonumDeposu(konumlar: [_cami])..detayYaniti = _detay();
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(_uygulama(depo, const HaritaEkrani()));
      await _bekle(tester);

      await tester.tap(find.text(_m.detay));
      await tester.pumpAndSettle();
      expect(find.byType(DetayEkrani), findsOneWidget);
      expect(find.text(_m.detayAdres), findsOneWidget);

      await tester.tap(find.text(_m.geri));
      await tester.pumpAndSettle();
      expect(find.byType(DetayEkrani), findsNothing);
    });
  });

  group('filtre paneli', () {
    test('süzgeç sorgu parametreleri ve etkin sayısı', () {
      const bos = HaritaSuzgeci();
      expect(bos.bos, isTrue);
      expect(bos.parametreler(), {'ozellik': <String>[]});

      final s = bos
          .ozellikle('kadinlar_bolumu', secili: true)
          .ozellikle('abdesthane', secili: true)
          .turle('mescit')
          .tesisle('avm');
      expect(s.etkinSayisi, 4);
      expect(s.kadinlarBolumu, isTrue);
      expect(s.yalnizcaMescit, isTrue);
      expect(s.parametreler(), {
        'tur': 'mescit',
        'tesis_turu': 'avm',
        'ozellik': ['abdesthane', 'kadinlar_bolumu'],
      });
      expect(s.ozellikle('abdesthane', secili: false).etkinSayisi, 3);
      // Sıra farkı eşitliği bozmaz
      expect(
        const HaritaSuzgeci(ozellikler: {'a', 'b'}),
        const HaritaSuzgeci(ozellikler: {'b', 'a'}),
      );
    });

    testWidgets(
        'paneldeki seçimler "Sonuçları göster" ile haritaya uygulanır; rozet sayıyı gösterir',
        (tester) async {
      final depo = SahteKonumDeposu(konumlar: [_cami]);
      await tester.binding.setSurfaceSize(const Size(390, 844));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(_uygulama(depo, const HaritaEkrani()));
      await _bekle(tester);
      final ilkIstek = depo.istenenSuzgecler.length;

      await tester.tap(find.text(_m.suzgecler));
      await tester.pumpAndSettle();
      expect(find.byType(SuzgecPaneli), findsOneWidget);
      // Yalnızca filtrelenebilir olanaklar listelenir
      expect(find.text('Tarihi cami'), findsNothing);

      await tester.tap(find.text(_m.suzgecYalnizMescit));
      await tester.tap(find.text('Abdesthane'));
      await tester.pump();
      // Liste tembel çizilir: önce satır oluşana kadar kaydır, sonra görünür alana getir
      await tester.scrollUntilVisible(
        find.text('Alışveriş merkezi'),
        100,
        scrollable: find
            .descendant(
              of: find.byType(SuzgecPaneli),
              matching: find.byType(Scrollable),
            )
            .first,
      );
      await tester.ensureVisible(find.text('Alışveriş merkezi'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Alışveriş merkezi'));
      await tester.pump();
      // Panel açıkken harita yeniden yüklenmez
      expect(depo.istenenSuzgecler.length, ilkIstek);

      await tester.tap(find.text(_m.suzgecGoster));
      await tester.pumpAndSettle();

      final son = depo.istenenSuzgecler.last;
      expect(son.tur, 'mescit');
      expect(son.tesisTuru, 'avm');
      expect(son.ozellikler, {'abdesthane'});
      expect(
        find.bySemanticsLabel(_m.cipEtkin(_m.suzgecler, '3')),
        findsOneWidget,
      );
      // Hızlı "Mescitler" çipi aynı süzgeci seçili gösterir
      final cip = tester.widget<HizliSuzgecCipi>(
        find.ancestor(
          of: find.text(_m.suzgecMescit),
          matching: find.byType(HizliSuzgecCipi),
        ),
      );
      expect(cip.secili, isTrue);
    });

    testWidgets('Temizle paneldeki seçimleri sıfırlar', (tester) async {
      final depo = SahteKonumDeposu();
      HaritaSuzgeci? sonuc;
      await tester.pumpWidget(
        _uygulama(
          depo,
          Builder(
            builder: (context) => Scaffold(
              body: TextButton(
                onPressed: () async => sonuc = await suzgecPaneliniAc(
                  context,
                  const HaritaSuzgeci(ozellikler: {'abdesthane'}, tur: 'cami'),
                ),
                child: const Text('aç'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('aç'));
      await tester.pumpAndSettle();
      await tester.tap(find.text(_m.temizle));
      await tester.pump();
      await tester.tap(find.text(_m.suzgecGoster));
      await tester.pumpAndSettle();
      expect(sonuc, const HaritaSuzgeci());
    });
  });
}
