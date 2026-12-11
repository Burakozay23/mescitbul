// Tasarım Faz 2: harita ekranı (sahte harita, konum ve depo ile).

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mescitbul/core/ag/api_istemcisi.dart';
import 'package:mescitbul/core/konum/cihaz_konumu.dart';
import 'package:mescitbul/core/l10n/metinler.dart';
import 'package:mescitbul/core/map/harita_saglayici.dart';
import 'package:mescitbul/core/map/harita_turleri.dart';
import 'package:mescitbul/core/theme/tema.dart';
import 'package:mescitbul/features/map/data/konum_deposu.dart';
import 'package:mescitbul/features/map/data/konum_modelleri.dart';
import 'package:mescitbul/features/map/presentation/harita_ekrani.dart';
import 'package:mescitbul/features/search/presentation/arama_ekrani.dart';

import 'sahteler.dart';

/// Testlerde metinler uygulamanın sözlüğünden okunur (ekranla aynı kaynak).
final _m = lookupUygulamaMetinleri(const Locale('tr'));

final _uzak = ornekKonum('a', 'Ahmet Camii', 40.905, 29.21);
final _yakin = ornekKonum('b', 'Zeynep Camii', 40.9001, 29.2001);

Future<SahteKonumDeposu> _ac(
  WidgetTester tester, {
  SahteCihazKonumu? konum,
  SahteKonumDeposu? depo,
  SahteDenetleyici? denetleyici,
  double yaziOlcegi = 1,
}) async {
  final d = depo ?? SahteKonumDeposu(konumlar: [_uzak, _yakin]);
  await tester.binding.setSurfaceSize(const Size(390, 844));
  addTearDown(() => tester.binding.setSurfaceSize(null));
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        haritaOlusturucuSaglayici.overrideWithValue(
          sahteHarita(denetleyici ?? SahteDenetleyici()),
        ),
        cihazKonumuSaglayici.overrideWithValue(konum ?? SahteCihazKonumu()),
        konumDeposuSaglayici.overrideWithValue(d),
      ],
      child: MaterialApp(
        locale: uygulamaDili,
        supportedLocales: UygulamaMetinleri.supportedLocales,
        localizationsDelegates: uygulamaCeviriTemsilcileri,
        theme: Tema.acik(),
        home: MediaQuery(
          data: MediaQueryData(
            size: const Size(390, 844),
            textScaler: TextScaler.linear(yaziOlcegi),
          ),
          child: const HaritaEkrani(),
        ),
      ),
    ),
  );
  // Sahte harita bir sonraki karede hazır olur; ardından veri yüklenir
  for (var i = 0; i < 5; i++) {
    await tester.pump(const Duration(milliseconds: 50));
  }
  return d;
}

void main() {
  testWidgets(
      'konum izni yoksa çökmez, ada göre sıralar ve izin gerektiğini söyler',
      (tester) async {
    await _ac(tester);

    expect(find.text(_m.aramaIpucu), findsOneWidget);
    expect(find.text('Ahmet Camii'), findsOneWidget); // ada göre ilk kart
    expect(
      find.textContaining(_m.mesafeIcinIzin, findRichText: true),
      findsWidgets,
    );
    expect(find.text('1 / 2'), findsOneWidget);
  });

  testWidgets(
      'konum varsa en yakın kayıt seçili ve mesafesi görünür (sıfır dokunuş)',
      (tester) async {
    final denetleyici = SahteDenetleyici();
    await _ac(
      tester,
      konum: SahteCihazKonumu(
        izinDurumu: KonumIzni.verildi,
        konumDegeri: (enlem: 40.9, boylam: 29.2),
      ),
      denetleyici: denetleyici,
    );

    expect(find.text('Zeynep Camii'), findsOneWidget);
    expect(find.text('10 m · 1 dk.'), findsOneWidget);
    expect(
      denetleyici.gidilenler,
      isNotEmpty,
    ); // harita kullanıcının konumuna gitti
  });

  testWidgets(
      'kartı parmakla kaydırınca harita gider; yeni veri gelince harita yerinde kalır',
      (tester) async {
    final denetleyici = SahteDenetleyici();
    final depo = await _ac(tester, denetleyici: denetleyici);
    expect(find.text('1 / 2'), findsOneWidget);

    await tester.drag(find.byType(PageView), const Offset(-300, 0));
    await tester.pumpAndSettle();
    expect(find.text('2 / 2'), findsOneWidget);
    expect(
      denetleyici.gidilenler,
      hasLength(1),
    ); // kullanıcı kaydırdı → harita gitti

    Future<void> kameraDurdu() async {
      denetleyici.parametreler!.onKameraDurdu();
      for (var i = 0; i < 5; i++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
    }

    // Kullanıcı haritayı çok uzaklaştırdı (kartlar kaybolur), sonra başka bir yere
    // yakınlaştırdı. Kart şeridi geri gelir; harita kullanıcının baktığı yerde kalmalı.
    denetleyici.gidilenler.clear();
    denetleyici.sinir = const HaritaSinirlari(
      bati: 28.0,
      guney: 40.5,
      dogu: 30.0,
      kuzey: 41.5,
    );
    await kameraDurdu();
    expect(find.byType(PageView), findsNothing);

    denetleyici.sinir = SahteDenetleyici.kucukAlan;
    depo.konumlar = [_uzak];
    await kameraDurdu();
    expect(find.text('1 / 1'), findsOneWidget);
    expect(find.text('Ahmet Camii'), findsOneWidget);
    expect(denetleyici.gidilenler, isEmpty);
  });

  testWidgets('aramada seçilen mescide gider, seçilen semti ekrana sığdırır',
      (tester) async {
    final denetleyici = SahteDenetleyici();
    final depo = await _ac(tester, denetleyici: denetleyici);
    depo
      ..aramaSonucu = [_yakin]
      ..bolgeSonucu = [
        const Bolge(
          tur: 'ilce',
          id: 'i1',
          ad: 'Pendik',
          il: 'İstanbul',
          sinirKutusu: SahteDenetleyici.kucukAlan,
        ),
      ];

    Future<void> araVeSec(String sonuc) async {
      await tester.tap(find.text(_m.aramaIpucu));
      await tester.pumpAndSettle();
      expect(find.byType(AramaEkrani), findsOneWidget);
      await tester.enterText(find.byType(TextField), 'pendik');
      await tester.pump(AramaEkrani.beklemeSuresi);
      await tester.pump();
      await tester.tap(find.text(sonuc));
      await tester.pumpAndSettle();
    }

    denetleyici.gidilenler.clear();
    await araVeSec('Zeynep Camii');
    expect(find.byType(AramaEkrani), findsNothing);
    expect(denetleyici.gidilenler.single.enlem, _yakin.enlem);
    expect(denetleyici.gidilenler.single.boylam, _yakin.boylam);

    denetleyici.gidilenler.clear();
    denetleyici.gidilenYakinliklar.clear();
    await araVeSec('Pendik');
    const a = SahteDenetleyici.kucukAlan;
    expect(denetleyici.gidilenler.single.enlem, (a.guney + a.kuzey) / 2);
    expect(denetleyici.gidilenler.single.boylam, (a.bati + a.dogu) / 2);
    // ~2 km'lik alan 390 dp genişliğe sığar: sokak düzeyine yakın bir yakınlık
    expect(denetleyici.gidilenYakinliklar.single, inInclusiveRange(13, 15));
  });

  testWidgets('izin yokken Konumum açıklamalı izin panelini açar',
      (tester) async {
    await _ac(tester);
    await tester.tap(find.text(_m.konumum));
    await tester.pumpAndSettle();
    expect(find.text(_m.izinBaslik), findsOneWidget);
    expect(find.text(_m.izinVer), findsOneWidget);
  });

  testWidgets(
      'süzgeç çipi backend sorgusuna yansır, sonuç yoksa temizleme önerilir',
      (tester) async {
    final depo = await _ac(tester);
    depo.konumlar = [];
    // Çip satırı yana kayar; test yazı tipi geniş olduğu için önce görünür alana getirilir
    await tester.ensureVisible(find.text(_m.suzgecKadinlar));
    await tester.pump();
    await tester.tap(find.text(_m.suzgecKadinlar));
    for (var i = 0; i < 5; i++) {
      await tester.pump(const Duration(milliseconds: 50));
    }

    expect(depo.istenenSuzgecler.last.kadinlarBolumu, isTrue);
    expect(find.text(_m.bosSuzgecli), findsOneWidget);
    expect(find.text(_m.suzgecleriTemizle), findsOneWidget);
  });

  testWidgets('ağ hatasında anlaşılır mesaj ve Tekrar dene görünür',
      (tester) async {
    await _ac(
      tester,
      depo: SahteKonumDeposu(
        hata: const ApiHatasi('BAGLANTI_YOK'),
      ),
    );
    expect(find.text(_m.hataBaglantiYok), findsOneWidget);
    expect(find.text(_m.tekrarDene), findsOneWidget);
  });

  testWidgets('alan çok büyükse sorgu atılmaz, yakınlaştırma istenir',
      (tester) async {
    final depo = await _ac(
      tester,
      denetleyici: SahteDenetleyici(
        sinir:
            const HaritaSinirlari(bati: 28, guney: 40.5, dogu: 30, kuzey: 41.5),
      ),
    );
    expect(depo.istenenSuzgecler, isEmpty);
    expect(find.text(_m.yakinlastir), findsOneWidget);
  });

  testWidgets('%200 yazı ölçeğinde harita ekranında taşma yok', (tester) async {
    await _ac(tester, yaziOlcegi: 2);
    expect(tester.takeException(), isNull);
  });
}
