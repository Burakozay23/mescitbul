import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/ag/api_istemcisi.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/theme/tema.dart';
import '../data/konum_deposu.dart';
import '../data/konum_modelleri.dart';

/// Filtre panelini alt panel olarak açar. "Sonuçları göster" ile yeni süzgeç döner;
/// panel kapatılırsa `null` (süzgeç değişmez).
Future<HaritaSuzgeci?> suzgecPaneliniAc(
  BuildContext context,
  HaritaSuzgeci mevcut,
) =>
    showModalBottomSheet<HaritaSuzgeci>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      // Alt menünün de üstünde açılır: panel açıkken sekmeler değiştirilemesin
      useRootNavigator: true,
      builder: (_) => SuzgecPaneli(baslangic: mevcut),
    );

/// Tür, bulunduğu yer (tesis türü) ve olanaklar. Seçimler panel içinde tutulur; harita
/// yalnızca "Sonuçları göster"e basılınca değişir (her dokunuşta yeniden yüklenmez).
class SuzgecPaneli extends ConsumerStatefulWidget {
  const SuzgecPaneli({super.key, required this.baslangic});

  final HaritaSuzgeci baslangic;

  @override
  ConsumerState<SuzgecPaneli> createState() => _SuzgecPaneliState();
}

/// RadioGroup'ta "Hepsi" seçeneğinin değeri (boş değer yerine)
const _hepsi = '';

class _SuzgecPaneliState extends ConsumerState<SuzgecPaneli> {
  late HaritaSuzgeci _suzgec = widget.baslangic;

  @override
  Widget build(BuildContext context) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final yukseklik = MediaQuery.sizeOf(context).height * 0.85;
    return ConstrainedBox(
      constraints: BoxConstraints(maxHeight: yukseklik),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(
              Bosluk.l,
              0,
              Bosluk.l,
              Bosluk.s,
            ),
            child: Semantics(
              header: true,
              child: Text(m.suzgecler, style: yazi.titleLarge),
            ),
          ),
          Flexible(
            child: ListView(
              shrinkWrap: true,
              padding: const EdgeInsets.symmetric(horizontal: Bosluk.s),
              children: [
                _Baslik(m.suzgecTur),
                RadioGroup<String>(
                  groupValue: _suzgec.tur ?? _hepsi,
                  onChanged: (v) => setState(
                    () => _suzgec = _suzgec.turle(
                      v == null || v == _hepsi ? null : v,
                    ),
                  ),
                  child: Column(
                    children: [
                      RadioListTile<String>(
                        value: _hepsi,
                        title: Text(m.suzgecHepsi),
                      ),
                      RadioListTile<String>(
                        value: 'cami',
                        title: Text(m.suzgecYalnizCami),
                      ),
                      RadioListTile<String>(
                        value: 'mescit',
                        title: Text(m.suzgecYalnizMescit),
                      ),
                    ],
                  ),
                ),
                _Baslik(m.suzgecOlanaklar),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
                  child: Text(m.suzgecOlanaklarAciklama, style: yazi.bodySmall),
                ),
                ..._olanaklar(),
                _Baslik(m.suzgecYer),
                ..._yerler(),
              ],
            ),
          ),
          const Divider(height: 1),
          Padding(
            padding: const EdgeInsets.all(Bosluk.m),
            child: Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: _suzgec.bos
                        ? null
                        : () => setState(() => _suzgec = const HaritaSuzgeci()),
                    child: Text(m.temizle),
                  ),
                ),
                const SizedBox(width: Bosluk.s),
                Expanded(
                  flex: 2,
                  child: FilledButton(
                    onPressed: () => Navigator.of(context).pop(_suzgec),
                    child: Text(m.suzgecGoster),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  List<Widget> _olanaklar() {
    final tanimlar = ref.watch(ozellikTanimlariSaglayici);
    return switch (tanimlar) {
      AsyncData(:final value) => [
          for (final o in value)
            if (o.filtrelenebilir)
              CheckboxListTile(
                value: _suzgec.ozellikler.contains(o.anahtar),
                onChanged: (v) => setState(
                  () => _suzgec =
                      _suzgec.ozellikle(o.anahtar, secili: v ?? false),
                ),
                title: Text(o.etiket),
                controlAffinity: ListTileControlAffinity.leading,
              ),
        ],
      AsyncError(:final error) => [
          _Hata(
            hata: error,
            onTekrar: () => ref.invalidate(ozellikTanimlariSaglayici),
          ),
        ],
      _ => [const _Yukleniyor()],
    };
  }

  List<Widget> _yerler() {
    final turler = ref.watch(tesisTurleriSaglayici);
    return switch (turler) {
      AsyncData(:final value) => [
          RadioGroup<String>(
            groupValue: _suzgec.tesisTuru ?? _hepsi,
            onChanged: (v) => setState(
              () => _suzgec =
                  _suzgec.tesisle(v == null || v == _hepsi ? null : v),
            ),
            child: Column(
              children: [
                RadioListTile<String>(
                  value: _hepsi,
                  title: Text(context.metinler.suzgecHepsi),
                ),
                for (final t in value)
                  RadioListTile<String>(
                    value: t.anahtar,
                    title: Text(t.etiket),
                  ),
              ],
            ),
          ),
        ],
      AsyncError(:final error) => [
          _Hata(
            hata: error,
            onTekrar: () => ref.invalidate(tesisTurleriSaglayici),
          ),
        ],
      _ => [const _Yukleniyor()],
    };
  }
}

class _Baslik extends StatelessWidget {
  const _Baslik(this.metin);

  final String metin;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(
        Bosluk.m,
        Bosluk.m,
        Bosluk.m,
        Bosluk.xs,
      ),
      child: Semantics(
        header: true,
        child: Text(metin, style: Theme.of(context).textTheme.titleMedium),
      ),
    );
  }
}

class _Yukleniyor extends StatelessWidget {
  const _Yukleniyor();

  @override
  Widget build(BuildContext context) => const Padding(
        padding: EdgeInsets.all(Bosluk.m),
        child: Center(child: CircularProgressIndicator()),
      );
}

class _Hata extends StatelessWidget {
  const _Hata({required this.hata, required this.onTekrar});

  final Object hata;
  final VoidCallback onTekrar;

  @override
  Widget build(BuildContext context) {
    final m = context.metinler;
    final h = hata;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
      child: Row(
        children: [
          Expanded(
            child: Text(
              h is ApiHatasi ? h.mesaj(m) : m.hataBilinmeyen(m.yanitYok),
              style: Theme.of(context).textTheme.bodyMedium,
            ),
          ),
          TextButton(onPressed: onTekrar, child: Text(m.tekrarDene)),
        ],
      ),
    );
  }
}
