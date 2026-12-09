// Tasarım Faz 1: durum modeli, rozet, iğne ve temel bileşenler.

import 'package:flutter/semantics.dart' show SemanticsAction;
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/durum/kayit_durumu.dart';
import 'package:mescitbul/core/theme/tema.dart';
import 'package:mescitbul/core/widgets/durum_rozeti.dart';
import 'package:mescitbul/core/widgets/harita_ignesi.dart';
import 'package:mescitbul/features/vitrin/bilesen_vitrini.dart';

/// Testlerde metinler uygulamanın sözlüğünden okunur (ekranla aynı kaynak).
final _m = lookupUygulamaMetinleri(const Locale('tr'));

Widget _sar(Widget icerik, {double yaziOlcegi = 1.0}) {
  return MaterialApp(
    locale: uygulamaDili,
    supportedLocales: UygulamaMetinleri.supportedLocales,
    localizationsDelegates: uygulamaCeviriTemsilcileri,
    theme: Tema.acik(),
    home: MediaQuery(
      data: MediaQueryData(textScaler: TextScaler.linear(yaziOlcegi)),
      child: icerik,
    ),
  );
}

Future<void> _vitriniAc(
  WidgetTester tester, {
  double genislik = 390,
  double yaziOlcegi = 1.0,
}) async {
  // Uzun ekran: vitrindeki tüm bileşenler aynı anda çizilsin
  await tester.binding.setSurfaceSize(Size(genislik, 5000));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(_sar(const BilesenVitrini(), yaziOlcegi: yaziOlcegi));
  // Vitrinde sürekli dönen "konum alınıyor" göstergesi var; pumpAndSettle bitmez
  await tester.pump(const Duration(milliseconds: 300));
}

void main() {
  group('Görünen durum önceliği (bizim verimizle)', () {
    test('bekleyen kendi önerim her şeyden önce gelir', () {
      expect(
        gorunenDurum(
          GuvenBilgisi(
            kendiOnerimBekliyor: true,
            acikRaporSayisi: 2,
            dogrulamaZamani: DateTime(2026, 12, 1),
          ),
        ),
        KayitDurumu.onayBekliyor,
      );
    });

    test('açık bildirim doğrulamanın önüne geçer', () {
      expect(
        gorunenDurum(
          GuvenBilgisi(
            acikRaporSayisi: 1,
            dogrulamaZamani: DateTime(2026, 12, 1),
          ),
        ),
        KayitDurumu.inceleniyor,
      );
    });

    test('yerinde doğrulanan kayıt "Doğrulandı" görünür', () {
      expect(
        gorunenDurum(
          GuvenBilgisi(
            dogrulamaZamani: DateTime(2026, 12, 1),
            dogrulamaYontemi: DogrulamaYontemi.kullaniciGpsFotograf,
          ),
        ),
        KayitDurumu.dogrulandi,
      );
    });

    test('backend kaydı doğrulandı diyorsa "Doğrulandı" görünür', () {
      expect(
        gorunenDurum(const GuvenBilgisi(kayitDogrulandi: true)),
        KayitDurumu.dogrulandi,
      );
      expect(
        gorunenDurum(
          const GuvenBilgisi(kayitDogrulandi: true, acikRaporSayisi: 1),
        ),
        KayitDurumu.inceleniyor,
      );
    });

    test('kimse yerinde bakmadıysa "Henüz doğrulanmadı" görünür', () {
      expect(
        gorunenDurum(const GuvenBilgisi()),
        KayitDurumu.henuzDogrulanmadi,
      );
    });
  });

  test('4 durumun etiketi, ikonu ve iğne şekli birbirinden farklı', () {
    final stiller = KayitDurumu.values.map(durumStili).toList();
    expect(stiller, hasLength(4));
    expect(
      KayitDurumu.values.map((d) => durumEtiketi(d, _m)).toSet(),
      hasLength(4),
    );
    expect(stiller.map((s) => s.ikon).toSet(), hasLength(4));
    // Gri tonlamada da ayırt edilsin diye her durumun şekli ayrı
    expect(stiller.map((s) => s.igneSekli).toSet(), hasLength(4));
  });

  for (final durum in KayitDurumu.values) {
    testWidgets('rozet ikon + tek etiket gösterir: ${durum.name}',
        (tester) async {
      final stil = durumStili(durum);
      await tester.pumpWidget(_sar(Scaffold(body: DurumRozeti(durum: durum))));
      expect(find.text(durumEtiketi(durum, _m)), findsOneWidget);
      expect(find.byIcon(stil.ikon), findsOneWidget);
      expect(find.bySemanticsLabel(durumEtiketi(durum, _m)), findsOneWidget);
    });
  }

  testWidgets('seçili iğne %18 büyür ve adı görünür', (tester) async {
    Widget igne({required bool secili}) => _sar(
          Scaffold(
            body: Center(
              child: HaritaIgnesi(
                durum: KayitDurumu.dogrulandi,
                secili: secili,
                ad: 'Deneme Mescidi',
                erisimEtiketi: 'Deneme Mescidi, 100 metre, Doğrulandı',
              ),
            ),
          ),
        );

    await tester.pumpWidget(igne(secili: false));
    final normal = tester.getSize(find.byType(CustomPaint).last);
    expect(find.text('Deneme Mescidi'), findsNothing);

    await tester.pumpWidget(igne(secili: true));
    final secili = tester.getSize(find.byType(CustomPaint).last);
    expect(find.text('Deneme Mescidi'), findsOneWidget);
    expect(
      secili.width,
      closeTo(normal.width * HaritaIgnesi.seciliOlcek, 0.01),
    );
    expect(
      find.bySemanticsLabel('Deneme Mescidi, 100 metre, Doğrulandı'),
      findsOneWidget,
    );
  });

  testWidgets('iğnenin dokunma alanı en az 48 × 52', (tester) async {
    await tester.pumpWidget(
      _sar(
        Scaffold(
          body: Center(
            child: HaritaIgnesi(
              durum: KayitDurumu.henuzDogrulanmadi,
              erisimEtiketi: 'Deneme',
              onTap: () {},
            ),
          ),
        ),
      ),
    );
    final alan = tester.getSize(find.byType(GestureDetector).first);
    expect(alan.width, greaterThanOrEqualTo(Boyut.igneDokunmaGenisligi));
    expect(alan.height, greaterThanOrEqualTo(Boyut.igneDokunmaYuksekligi));
  });

  testWidgets('vitrindeki tüm dokunma hedefleri ≥ 48 dp ve etiketli',
      (tester) async {
    final kol = tester.ensureSemantics();
    await _vitriniAc(tester);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    kol.dispose();
  });

  testWidgets('ekran okuyucu iğneye, kümeye ve düğmelere dokunabilir',
      (tester) async {
    final kol = tester.ensureSemantics();
    await _vitriniAc(tester);
    for (final etiket in [
      'Filtre, 1 etkin',
      'Liste',
      'Konumum',
      '12 mescit bir arada. Yakınlaştırmak için dokun.',
    ]) {
      final dugum = tester.getSemantics(find.bySemanticsLabel(etiket));
      expect(
        dugum.getSemanticsData().hasAction(SemanticsAction.tap),
        isTrue,
        reason: etiket,
      );
    }
    final igneler =
        find.bySemanticsLabel(RegExp(r'^Örnek Çarşı Mescidi, 180 metre'));
    expect(igneler, findsNWidgets(4));
    kol.dispose();
  });

  testWidgets('%200 yazı ölçeğinde 360 dp genişlikte taşma yok',
      (tester) async {
    await _vitriniAc(tester, genislik: 360, yaziOlcegi: 2.0);
    expect(tester.takeException(), isNull);
  });

  testWidgets('süzgeç çipi seçilince onay ikonu ve durum değişir',
      (tester) async {
    await _vitriniAc(tester);
    final son30 = find.bySemanticsLabel('Son 30 gün');
    expect(
      tester.getSemantics(son30),
      matchesSemantics(
        isButton: true,
        hasToggledState: true,
        isToggled: false,
        hasTapAction: true,
        label: 'Son 30 gün',
      ),
    );
    await tester.tap(son30);
    await tester.pump(const Duration(milliseconds: 300));
    expect(
      tester.getSemantics(son30),
      matchesSemantics(
        isButton: true,
        hasToggledState: true,
        isToggled: true,
        hasTapAction: true,
        label: 'Son 30 gün',
      ),
    );
  });
}
