import 'package:cupertino_ui/cupertino_ui.dart'
    show GlobalCupertinoLocalizations;
// Flutter 3.47+: Material ve Cupertino çevirileri kendi paketlerine taşındı;
// flutter_localizations'tan yalnızca widget çevirileri alınır.
import 'package:flutter_localizations/flutter_localizations.dart'
    show GlobalWidgetsLocalizations;
import 'package:material_ui/material_ui.dart';

import 'uygulama_metinleri.dart';

export 'uygulama_metinleri.dart';

/// Arayüz metinleri `metinler_tr.arb` dosyasındadır (tek kaynak); `UygulamaMetinleri`
/// sınıfı derlemede bu dosyadan üretilir (l10n.yaml). Ekranlarda metin doğrudan yazılmaz:
/// `context.metinler.yolTarifi` gibi okunur. Başka bir dil eklemek için yalnızca yeni bir
/// `metinler_<dil>.arb` dosyası gerekir.
extension MetinlerUzantisi on BuildContext {
  UygulamaMetinleri get metinler => UygulamaMetinleri.of(this);
}

/// Uygulamanın dili ve çeviri kaynakları (uygulama ve testler aynısını kullanır).
const uygulamaDili = Locale('tr');
const uygulamaCeviriTemsilcileri = <LocalizationsDelegate<Object?>>[
  UygulamaMetinleri.delegate,
  GlobalMaterialLocalizations.delegate,
  GlobalWidgetsLocalizations.delegate,
  GlobalCupertinoLocalizations.delegate,
];
