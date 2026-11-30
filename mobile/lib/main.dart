import 'package:cupertino_ui/cupertino_ui.dart'
    show GlobalCupertinoLocalizations;
// Flutter 3.47+: Material ve Cupertino çevirileri kendi paketlerine taşındı;
// flutter_localizations'tan yalnızca widget çevirileri alınır.
import 'package:flutter_localizations/flutter_localizations.dart'
    show GlobalWidgetsLocalizations;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import 'core/l10n/metinler.dart';
import 'core/router/yonlendirici.dart';
import 'core/theme/tema.dart';

void main() {
  runApp(const ProviderScope(child: MescitBulUygulamasi()));
}

class MescitBulUygulamasi extends StatefulWidget {
  const MescitBulUygulamasi({super.key});

  @override
  State<MescitBulUygulamasi> createState() => _MescitBulUygulamasiState();
}

class _MescitBulUygulamasiState extends State<MescitBulUygulamasi> {
  // Yönlendirici uygulama ömrü boyunca bir kez oluşturulur (her build'de değil)
  late final GoRouter _yonlendirici = yonlendiriciOlustur();

  @override
  void dispose() {
    _yonlendirici.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp.router(
      title: Metinler.uygulamaAdi,
      debugShowCheckedModeBanner: false,
      theme: Tema.acik(),
      routerConfig: _yonlendirici,
      locale: const Locale('tr'),
      supportedLocales: const [Locale('tr')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
    );
  }
}
