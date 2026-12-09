// Faz 4: arama ekranı (sahte depo ile; ağa ihtiyaç duymaz).

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/map/harita_turleri.dart';
import 'package:mescitbul/core/theme/tema.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';
import 'package:mescitbul/features/search/presentation/arama_ekrani.dart';

import 'sahteler.dart';

/// Testlerde metinler uygulamanın sözlüğünden okunur (ekranla aynı kaynak).
final _m = lookupUygulamaMetinleri(const Locale('tr'));

const _merkez = HaritaNoktasi(40.99, 29.02);
const _kadikoy = Bolge(
  tur: 'ilce',
  id: 'i1',
  ad: 'Kadıköy',
  il: 'İstanbul',
  sinirKutusu: HaritaSinirlari(
    bati: 29.01,
    guney: 40.95,
    dogu: 29.11,
    kuzey: 41.01,
  ),
);
const _sinirsiz = Bolge(tur: 'ilce', id: 'i2', ad: 'Sınırsız İlçe');
final _cami = ornekKonum('k1', 'Kadıköy Camii', 40.991, 29.025);

/// Arama ekranını bir düğmenin arkasından açar; seçilen sonucu [secimler]'e yazar.
Future<void> _ac(
  WidgetTester tester,
  SahteKonumDeposu depo,
  List<AramaSecimi?> secimler, {
  double yaziOlcegi = 1,
}) async {
  await tester.binding.setSurfaceSize(const Size(390, 844));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(
    ProviderScope(
      overrides: [konumDeposuSaglayici.overrideWithValue(depo)],
      child: MaterialApp(
        locale: uygulamaDili,
        supportedLocales: UygulamaMetinleri.supportedLocales,
        localizationsDelegates: uygulamaCeviriTemsilcileri,
        theme: Tema.acik(),
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context).copyWith(
            textScaler: TextScaler.linear(yaziOlcegi),
          ),
          child: child!,
        ),
        home: Builder(
          builder: (context) => Scaffold(
            body: Center(
              child: TextButton(
                onPressed: () async {
                  final s = await Navigator.of(context).push(
                    MaterialPageRoute<AramaSecimi>(
                      builder: (_) => const AramaEkrani(
                        merkez: _merkez,
                        kullaniciKonumu: (enlem: 40.99, boylam: 29.02),
                      ),
                    ),
                  );
                  secimler.add(s);
                },
                child: const Text('aç'),
              ),
            ),
          ),
        ),
      ),
    ),
  );
  await tester.tap(find.text('aç'));
  await tester.pumpAndSettle();
}

Future<void> _yazVeBekle(WidgetTester tester, String metin) async {
  await tester.enterText(find.byType(TextField), metin);
  await tester.pump(AramaEkrani.beklemeSuresi);
  await tester.pump();
}

void main() {
  testWidgets('her tuşta değil, yazma durunca 300 ms sonra bir kez arar',
      (tester) async {
    final depo = SahteKonumDeposu();
    await _ac(tester, depo, []);

    await tester.enterText(find.byType(TextField), 'k');
    await tester.pump(const Duration(milliseconds: 500));
    expect(depo.arananlar, isEmpty); // tek harfle aranmaz

    await tester.enterText(find.byType(TextField), 'ka');
    await tester.pump(const Duration(milliseconds: 100));
    await tester.enterText(find.byType(TextField), 'kad');
    await tester.pump(const Duration(milliseconds: 100));
    await tester.enterText(find.byType(TextField), 'kadı');
    expect(depo.arananlar, isEmpty);

    await tester.pump(AramaEkrani.beklemeSuresi);
    expect(depo.arananlar, ['kadı']);
  });

  testWidgets('semtler ve mescitler ayrı başlıkla; sınırı bilinmeyen semt yok',
      (tester) async {
    final depo = SahteKonumDeposu()
      ..bolgeSonucu = [_kadikoy, _sinirsiz]
      ..aramaSonucu = [_cami];
    await _ac(tester, depo, []);
    await _yazVeBekle(tester, 'kadıköy');

    expect(find.text(_m.bolgelerBaslik), findsOneWidget);
    expect(find.text(_m.mescitlerBaslik), findsOneWidget);
    expect(find.text('Kadıköy'), findsOneWidget);
    expect(find.text('Sınırsız İlçe'), findsNothing);
    expect(find.text('Kadıköy Camii'), findsOneWidget);
    expect(find.text('İlçe · İstanbul'), findsOneWidget);
  });

  testWidgets('mescide dokununca seçim haritaya döner', (tester) async {
    final secimler = <AramaSecimi?>[];
    final depo = SahteKonumDeposu()..aramaSonucu = [_cami];
    await _ac(tester, depo, secimler);
    await _yazVeBekle(tester, 'kadıköy');

    await tester.tap(find.text('Kadıköy Camii'));
    await tester.pumpAndSettle();

    expect(secimler.single, isA<KonumSecimi>());
    expect((secimler.single! as KonumSecimi).konum.id, 'k1');
  });

  testWidgets('semte dokununca bölge seçimi döner', (tester) async {
    final secimler = <AramaSecimi?>[];
    final depo = SahteKonumDeposu()..bolgeSonucu = [_kadikoy];
    await _ac(tester, depo, secimler);
    await _yazVeBekle(tester, 'kadıköy');

    await tester.tap(find.text('Kadıköy'));
    await tester.pumpAndSettle();

    expect((secimler.single! as BolgeSecimi).bolge.id, 'i1');
  });

  testWidgets('Geri seçim yapmadan döner', (tester) async {
    final secimler = <AramaSecimi?>[];
    await _ac(tester, SahteKonumDeposu(), secimler);
    await tester.tap(find.text(_m.geri));
    await tester.pumpAndSettle();
    expect(secimler, [null]);
  });

  testWidgets('sonuç yoksa sorguyu söyler ve yeni mescit eklemeyi önerir',
      (tester) async {
    await _ac(tester, SahteKonumDeposu(), []);
    await _yazVeBekle(tester, 'xyzq');

    expect(find.text(_m.sonucYok('xyzq')), findsOneWidget);
    expect(find.text(_m.sonucYokOneri), findsOneWidget);
    expect(find.text(_m.katkiYeniMescit), findsOneWidget);
  });

  testWidgets('hata olursa mesaj ve Tekrar dene aynı aramayı yineler',
      (tester) async {
    final depo = SahteKonumDeposu()
      ..aramaHatasi = const ApiHatasi('BAGLANTI_YOK');
    await _ac(tester, depo, []);
    await _yazVeBekle(tester, 'fatih');
    expect(find.textContaining('Sunucuya ulaşılamadı'), findsOneWidget);

    depo
      ..aramaHatasi = null
      ..aramaSonucu = [_cami];
    await tester.tap(find.text(_m.tekrarDene));
    await tester.pump();

    expect(depo.arananlar, ['fatih', 'fatih']);
    expect(find.text('Kadıköy Camii'), findsOneWidget);
  });

  testWidgets('Temizle kutuyu boşaltır ve hızlı aramalara döner',
      (tester) async {
    final depo = SahteKonumDeposu()..aramaSonucu = [_cami];
    await _ac(tester, depo, []);
    await _yazVeBekle(tester, 'kadıköy');
    expect(find.text('Kadıköy Camii'), findsOneWidget);

    await tester.tap(find.text(_m.temizle));
    await tester.pump();

    expect(find.text('Kadıköy Camii'), findsNothing);
    expect(find.text(_m.hizliBaslik), findsOneWidget);
  });

  testWidgets('Metro hızlı araması merkeze yakın istasyon mescitlerini getirir',
      (tester) async {
    final depo = SahteKonumDeposu()
      ..aramaSonucu = [
        ornekKonum(
          'm1',
          'Kadıköy İstasyonu Mescidi',
          40.9906,
          29.0220,
          tesisTuru: 'metro_istasyonu',
        ),
      ];
    await _ac(tester, depo, []);

    await tester.tap(find.text(_m.hizliMetro));
    await tester.pump();

    final istek = depo.yakinIstekleri.single;
    expect(istek.tesisTuru, 'metro_istasyonu');
    expect((istek.enlem, istek.boylam), (_merkez.enlem, _merkez.boylam));
    expect(
      find.text(_m.yakindakiBaslik(_m.hizliMetro)),
      findsOneWidget,
    );
    expect(find.text('Kadıköy İstasyonu Mescidi'), findsOneWidget);
  });

  testWidgets('%200 yazı ölçeğinde arama ekranında taşma yok', (tester) async {
    final depo = SahteKonumDeposu()
      ..bolgeSonucu = [_kadikoy]
      ..aramaSonucu = [_cami];
    await _ac(tester, depo, [], yaziOlcegi: 2);
    expect(tester.takeException(), isNull);
    await _yazVeBekle(tester, 'kadıköy');
    expect(tester.takeException(), isNull);
  });
}
