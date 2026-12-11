// Faz 5C: Profil ekranı (giriş, çıkış, OpenStreetMap atfı) sahte oturumla.

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/theme/tema.dart';
import 'package:mescitbul/features/oturum/data/oturum_modelleri.dart';
import 'package:mescitbul/features/profile/presentation/profil_ekrani.dart';

import 'oturum_sahteleri.dart';

final _m = lookupUygulamaMetinleri(uygulamaDili);

const _kayitli = SaklananOturum(yenilemeKarti: 'k', kullanici: ornekKullanici);

Future<void> _ac(
  WidgetTester tester, {
  SahteKartKasasi? kasa,
  SahteGoogleGirisi? google,
  SahteKimlikDeposu? depo,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: oturumSahteleri(kasa: kasa, google: google, depo: depo),
      child: MaterialApp(
        theme: Tema.acik(),
        locale: uygulamaDili,
        supportedLocales: UygulamaMetinleri.supportedLocales,
        localizationsDelegates: uygulamaCeviriTemsilcileri,
        home: const ProfilEkrani(),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Misafir: açıklama, giriş düğmesi ve OpenStreetMap atfı görünür',
      (tester) async {
    await _ac(tester);

    expect(find.text(_m.profilMisafirAciklama), findsOneWidget);
    expect(find.text(_m.googleIleGiris), findsOneWidget);
    expect(find.text(_m.osmAtfi), findsOneWidget);
    expect(find.text(_m.osmLisansi), findsOneWidget);
  });

  testWidgets('Giriş düğmesi en az 48 dp yüksekliğinde', (tester) async {
    await _ac(tester);
    final boyut =
        tester.getSize(find.widgetWithText(FilledButton, _m.googleIleGiris));
    expect(boyut.height, greaterThanOrEqualTo(48));
  });

  testWidgets('Google ile giriş yapınca hesap bilgisi ve çıkış düğmesi görünür',
      (tester) async {
    await _ac(tester);

    await tester.tap(find.text(_m.googleIleGiris));
    await tester.pumpAndSettle();

    expect(find.text(ornekKullanici.eposta), findsOneWidget);
    expect(find.text(ornekKullanici.gorunenAd!), findsOneWidget);
    expect(find.text(_m.cikisYap), findsOneWidget);
    expect(find.text(_m.girisYapildiBilgi), findsOneWidget);
  });

  testWidgets('Giriş bu sürümde kapalıysa açıklama gösterilir', (tester) async {
    await _ac(tester, google: SahteGoogleGirisi(yapilandirildi: false));

    await tester.tap(find.text(_m.googleIleGiris));
    await tester.pumpAndSettle();

    expect(find.text(_m.girisKapali), findsOneWidget);
    expect(find.text(_m.cikisYap), findsNothing);
  });

  testWidgets('Çıkış onay ister; Vazgeç oturumu korur', (tester) async {
    final kasa = SahteKartKasasi(_kayitli);
    await _ac(tester, kasa: kasa);
    expect(find.text(ornekKullanici.eposta), findsOneWidget);

    await tester.tap(find.text(_m.cikisYap));
    await tester.pumpAndSettle();
    expect(find.text(_m.cikisOnayBaslik), findsOneWidget);

    await tester.tap(find.text(_m.vazgec));
    await tester.pumpAndSettle();
    expect(find.text(ornekKullanici.eposta), findsOneWidget);
    expect(kasa.kayit, isNotNull);
  });

  testWidgets('Çıkış onaylanınca misafir ekranına döner', (tester) async {
    final kasa = SahteKartKasasi(_kayitli);
    await _ac(tester, kasa: kasa);

    await tester.tap(find.text(_m.cikisYap));
    await tester.pumpAndSettle();
    await tester.tap(
      find.descendant(
        of: find.byType(AlertDialog),
        matching: find.text(_m.cikisYap),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text(_m.googleIleGiris), findsOneWidget);
    expect(kasa.kayit, isNull);
  });
}
