// Dosya adı bilinçli olarak widget_test.dart: "flutter create ." bu dosyayı zaten var
// gördüğü için kendi örnek testiyle değiştirmez.

import 'package:material_ui/material_ui.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/main.dart';

Future<void> _uygulamayiAc(WidgetTester tester) async {
  await tester.pumpWidget(const ProviderScope(child: MescitBulUygulamasi()));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('Uygulama Harita sekmesiyle açılır', (tester) async {
    await _uygulamayiAc(tester);

    expect(find.byType(NavigationBar), findsOneWidget);
    expect(find.text(Metinler.haritaYakinda), findsOneWidget);
  });

  testWidgets('Alt çubukta üç sekme var', (tester) async {
    await _uygulamayiAc(tester);

    expect(find.byType(NavigationDestination), findsNWidgets(3));
  });

  testWidgets('Sekmeler arasında geçiş yapılır', (tester) async {
    await _uygulamayiAc(tester);

    await tester.tap(_sekme(Metinler.sekmeNamazVakitleri));
    await tester.pumpAndSettle();
    expect(find.text(Metinler.namazVakitleriYakinda), findsOneWidget);

    await tester.tap(_sekme(Metinler.sekmeProfil));
    await tester.pumpAndSettle();
    expect(find.text(Metinler.profilYakinda), findsOneWidget);

    await tester.tap(_sekme(Metinler.sekmeHarita));
    await tester.pumpAndSettle();
    expect(find.text(Metinler.haritaYakinda), findsOneWidget);
  });
}

/// Sekmeyi yalnızca alt çubuğun içinde arar (aynı metin ekran başlığında da var)
Finder _sekme(String etiket) {
  return find.descendant(
    of: find.byType(NavigationBar),
    matching: find.text(etiket),
  );
}
