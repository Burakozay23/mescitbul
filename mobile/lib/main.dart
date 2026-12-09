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
      onGenerateTitle: (context) => context.metinler.uygulamaAdi,
      debugShowCheckedModeBanner: false,
      theme: Tema.acik(),
      routerConfig: _yonlendirici,
      locale: uygulamaDili,
      supportedLocales: UygulamaMetinleri.supportedLocales,
      localizationsDelegates: uygulamaCeviriTemsilcileri,
    );
  }
}
