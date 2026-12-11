import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../core/l10n/metinler.dart';
import '../../../core/theme/tema.dart';
import '../../oturum/data/oturum_modelleri.dart';
import '../../oturum/oturum_denetleyici.dart';
import '../../oturum/presentation/giris_dugmesi.dart';

final osmLisansAdresi = Uri.parse('https://www.openstreetmap.org/copyright');

class ProfilEkrani extends ConsumerWidget {
  const ProfilEkrani({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final durum = ref.watch(oturumSaglayici);

    return Scaffold(
      appBar: AppBar(title: Text(m.sekmeProfil)),
      body: ListView(
        padding: const EdgeInsets.all(Bosluk.l),
        children: [
          Text(m.hesabim, style: yazi.titleLarge),
          const SizedBox(height: Bosluk.m),
          switch (durum) {
            OturumYukleniyor() => const Center(
                child: Padding(
                  padding: EdgeInsets.all(Bosluk.l),
                  child: CircularProgressIndicator(),
                ),
              ),
            Misafir() => const _MisafirBolumu(),
            GirisYapildi(:final kullanici) =>
              _HesapBolumu(kullanici: kullanici),
          },
          const SizedBox(height: Bosluk.xl),
          const Divider(),
          const SizedBox(height: Bosluk.m),
          Text(m.hakkinda, style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          // OpenStreetMap verisi ODbL lisanslı: atıf zorunlu
          Text(m.osmAtfi, style: yazi.bodyLarge),
          const SizedBox(height: Bosluk.s),
          OutlinedButton.icon(
            onPressed: () => _osmLisansiniAc(context),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(Boyut.dugmeYuksekligi),
            ),
            icon: const Icon(Icons.open_in_new),
            label: Text(m.osmLisansi),
          ),
        ],
      ),
    );
  }

  Future<void> _osmLisansiniAc(BuildContext context) async {
    final m = context.metinler;
    final mesajlar = ScaffoldMessenger.of(context);
    final acildi =
        await launchUrl(osmLisansAdresi, mode: LaunchMode.externalApplication);
    if (!acildi) {
      mesajlar.showSnackBar(SnackBar(content: Text(m.baglantiAcilamadi)));
    }
  }
}

class _MisafirBolumu extends StatelessWidget {
  const _MisafirBolumu();

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          context.metinler.profilMisafirAciklama,
          style: Theme.of(context).textTheme.bodyLarge,
        ),
        const SizedBox(height: Bosluk.m),
        const GirisDugmesi(),
      ],
    );
  }
}

class _HesapBolumu extends ConsumerWidget {
  const _HesapBolumu({required this.kullanici});

  final Kullanici kullanici;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final ad = kullanici.gorunenAd;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Icon(
              Icons.account_circle,
              size: Boyut.buyukIkon,
              color: Theme.of(context).colorScheme.primary,
            ),
            const SizedBox(width: Bosluk.m),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (ad != null) Text(ad, style: yazi.titleMedium),
                  Text(kullanici.eposta, style: yazi.bodyLarge),
                ],
              ),
            ),
          ],
        ),
        const SizedBox(height: Bosluk.l),
        OutlinedButton.icon(
          onPressed: () => _cikisOnayi(context, ref),
          style: OutlinedButton.styleFrom(
            minimumSize: const Size.fromHeight(Boyut.dugmeYuksekligi),
          ),
          icon: const Icon(Icons.logout),
          label: Text(m.cikisYap),
        ),
      ],
    );
  }

  /// Yanlışlıkla dokunup oturumu kaybetmesin diye çıkış her zaman sorulur.
  Future<void> _cikisOnayi(BuildContext context, WidgetRef ref) async {
    final m = context.metinler;
    final onay = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(m.cikisOnayBaslik),
        content: Text(m.cikisOnayAciklama),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(false),
            child: Text(m.vazgec),
          ),
          FilledButton(
            onPressed: () => Navigator.of(context).pop(true),
            child: Text(m.cikisYap),
          ),
        ],
      ),
    );
    if (onay == true) await ref.read(oturumSaglayici.notifier).cikisYap();
  }
}
