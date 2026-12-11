// Dosya adı bilinçli olarak widget_test.dart: "flutter create ." bu dosyayı zaten var
// gördüğü için kendi örnek testiyle değiştirmez.

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/konum/cihaz_konumu.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/map/harita_saglayici.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';
import 'package:mescitbul/features/oturum/data/oturum_modelleri.dart';
import 'package:mescitbul/features/search/presentation/arama_ekrani.dart';
import 'package:mescitbul/main.dart';

import 'oturum_sahteleri.dart';
import 'sahteler.dart';

/// Testlerde metinler uygulamanın sözlüğünden okunur (ekranla aynı kaynak).
final _m = lookupUygulamaMetinleri(const Locale('tr'));

Future<void> _uygulamayiAc(
  WidgetTester tester, {
  SahteDenetleyici? denetleyici,
  SahteKonumDeposu? depo,
  SahteKartKasasi? kasa,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        ...oturumSahteleri(kasa: kasa),
        haritaOlusturucuSaglayici
            .overrideWithValue(sahteHarita(denetleyici ?? SahteDenetleyici())),
        cihazKonumuSaglayici.overrideWithValue(SahteCihazKonumu()),
        konumDeposuSaglayici.overrideWithValue(depo ?? SahteKonumDeposu()),
      ],
      child: const MescitBulUygulamasi(),
    ),
  );
  for (var i = 0; i < 5; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
}

/// Sekmeyi yalnızca alt çubuğun içinde arar
Finder _sekme(String etiket) => find.descendant(
      of: find.byType(NavigationBar),
      matching: find.text(etiket),
    );

void main() {
  testWidgets('Uygulama harita ekranıyla açılır', (tester) async {
    await _uygulamayiAc(tester);
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text(_m.aramaIpucu), findsOneWidget);
  });

  testWidgets('Alt menüde dört öğe var: Harita · Bildir · Vakitler · Profil',
      (tester) async {
    await _uygulamayiAc(tester);
    expect(find.byType(NavigationDestination), findsNWidgets(4));
    for (final etiket in [
      _m.sekmeHarita,
      _m.sekmeKatki,
      _m.sekmeNamazVakitleri,
      _m.sekmeProfil,
    ]) {
      expect(_sekme(etiket), findsOneWidget);
    }
  });

  testWidgets('Bildir düğmesi ve yazısı diğer sekmelerle aynı hizada',
      (tester) async {
    await _uygulamayiAc(tester);
    final harita = tester.getCenter(_sekme(_m.sekmeHarita));
    final bildir = tester.getCenter(_sekme(_m.sekmeKatki));
    expect(bildir.dy, closeTo(harita.dy, 0.5));
    final haritaIkonu = tester.getCenter(
      find.descendant(
        of: find.byType(NavigationBar),
        matching: find.byIcon(Icons.map),
      ),
    );
    final arti = tester.getCenter(find.byIcon(Icons.add));
    expect(arti.dy, closeTo(haritaIkonu.dy, 0.5));
  });

  testWidgets('Sekmeler arasında geçiş yapılır', (tester) async {
    await _uygulamayiAc(tester);

    await tester.tap(_sekme(_m.sekmeNamazVakitleri));
    await tester.pumpAndSettle();
    expect(find.text(_m.namazVakitleriYakinda), findsOneWidget);

    await tester.tap(_sekme(_m.sekmeProfil));
    await tester.pumpAndSettle();
    expect(find.text(_m.googleIleGiris), findsOneWidget);

    await tester.tap(_sekme(_m.sekmeHarita));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text(_m.aramaIpucu), findsOneWidget);
  });

  testWidgets('Bildir: misafire önce giriş istenir, harita yerinde kalır',
      (tester) async {
    await _uygulamayiAc(tester);
    await tester.tap(_sekme(_m.sekmeKatki));
    await tester.pumpAndSettle();
    expect(find.text(_m.katkiGirisGerekli), findsOneWidget);
    expect(find.text(_m.googleIleGiris), findsOneWidget);
    expect(find.text(_m.katkiYeniMescit), findsNothing);
    expect(find.text(_m.aramaIpucu), findsOneWidget);
  });

  testWidgets('Bildir: giriş yapmış kullanıcıya bildirim seçenekleri açılır',
      (tester) async {
    await _uygulamayiAc(
      tester,
      kasa: SahteKartKasasi(
        const SaklananOturum(yenilemeKarti: 'k', kullanici: ornekKullanici),
      ),
    );
    await tester.tap(_sekme(_m.sekmeKatki));
    await tester.pumpAndSettle();
    expect(find.text(_m.katkiGirisGerekli), findsNothing);
    expect(find.text(_m.katkiYeniMescit), findsOneWidget);
    expect(find.text(_m.katkiHataliKayit), findsOneWidget);
    expect(find.text(_m.aramaIpucu), findsOneWidget); // harita yerinde
  });

  testWidgets(
      'aramada klavye açıkken seçilen semt, klavye kapalıykenki yakınlıkla gösterilir',
      (tester) async {
    // Telefonda görülen hata: klavye açıkken alt menülü çerçeve küçülüyor, harita da
    // onunla küçülüp semt bu küçük alana sığdırılıyordu (Kadıköy → bütün Marmara).
    Future<double?> semtYakinligi({required bool klavye}) async {
      final denetleyici = SahteDenetleyici();
      final depo = SahteKonumDeposu()
        ..bolgeSonucu = [
          const Bolge(
            tur: 'ilce',
            id: 'i1',
            ad: 'Kadıköy',
            sinirKutusu: SahteDenetleyici.kucukAlan,
          ),
        ];
      await _uygulamayiAc(tester, denetleyici: denetleyici, depo: depo);
      await tester.tap(find.text(_m.aramaIpucu));
      await tester.pumpAndSettle();
      if (klavye) {
        tester.view.viewInsets =
            FakeViewPadding(bottom: 300 * tester.view.devicePixelRatio);
        await tester.pump();
      }
      await tester.enterText(find.byType(TextField), 'kadikoy');
      await tester.pump(AramaEkrani.beklemeSuresi);
      await tester.pump();
      await tester.tap(find.text('Kadıköy'));
      await tester.pump(); // seçim, klavye henüz kapanmadan işlenir
      await tester.pump();
      tester.view.resetViewInsets();
      await tester.pumpAndSettle();
      return denetleyici.gidilenYakinliklar.last;
    }

    addTearDown(tester.view.resetViewInsets);
    final klavyesiz = await semtYakinligi(klavye: false);
    await tester.pumpWidget(const SizedBox()); // eski harita durumu kalmasın
    final klavyeli = await semtYakinligi(klavye: true);
    expect(klavyeli, klavyesiz);
  });
}
