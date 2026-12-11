import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../features/oturum/data/oturum_modelleri.dart';
import '../../features/oturum/oturum_denetleyici.dart';
import '../../features/oturum/presentation/giris_dugmesi.dart';
import '../l10n/metinler.dart';
import '../theme/tema.dart';

/// Alt menü: Harita · [Bildir] · Vakitler · Profil.
///
/// "Bildir" bir sekme değildir; dokununca bildirim menüsü (alt panel) açılır. Diğer üçü
/// kendi gezinme yığınını koruyan sekmelerdir (StatefulShellRoute dalları 0, 1, 2).
class AnaIskelet extends StatelessWidget {
  const AnaIskelet({super.key, required this.kabuk});

  final StatefulNavigationShell kabuk;

  static final _katkiSirasi = 1;

  /// Menüdeki sıra → dal sırası (Bildir'in dalı yok)
  static int? _dal(int menuSirasi) => switch (menuSirasi) {
        0 => 0,
        2 => 1,
        3 => 2,
        _ => null,
      };

  static int _menuSirasi(int dal) => dal == 0 ? 0 : dal + 1;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      // Sekmeler klavyeye göre kendi içlerinde yer açar; kabuk (harita dahil) küçülmez
      resizeToAvoidBottomInset: false,
      body: kabuk,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _menuSirasi(kabuk.currentIndex),
        onDestinationSelected: (sira) {
          if (sira == _katkiSirasi) {
            _katkiMenusu(context);
            return;
          }
          final dal = _dal(sira)!;
          // Aynı sekmeye tekrar dokunulursa o sekmenin başına döner
          kabuk.goBranch(dal, initialLocation: dal == kabuk.currentIndex);
        },
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.map_outlined),
            selectedIcon: const Icon(Icons.map),
            label: context.metinler.sekmeHarita,
          ),
          NavigationDestination(
            icon: const _KatkiIkonu(),
            label: context.metinler.sekmeKatki,
          ),
          NavigationDestination(
            icon: const Icon(Icons.schedule_outlined),
            selectedIcon: const Icon(Icons.schedule),
            label: context.metinler.sekmeNamazVakitleri,
          ),
          NavigationDestination(
            icon: const Icon(Icons.person_outline),
            selectedIcon: const Icon(Icons.person),
            label: context.metinler.sekmeProfil,
          ),
        ],
      ),
    );
  }

  void _katkiMenusu(BuildContext context) {
    showModalBottomSheet<void>(
      context: context,
      useSafeArea: true,
      builder: (context) => Consumer(builder: (context, ref, _) {
        final yazi = Theme.of(context).textTheme;
        // Katkı için giriş gerekir; misafire önce kısa açıklama ve giriş düğmesi gösterilir
        final girisYapildi = ref.watch(oturumSaglayici) is GirisYapildi;
        return Padding(
          padding: const EdgeInsets.fromLTRB(Bosluk.l, 0, Bosluk.l, Bosluk.l),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(context.metinler.katkiBaslik, style: yazi.titleLarge),
              const SizedBox(height: Bosluk.m),
              if (!girisYapildi) ...[
                Text(context.metinler.katkiGirisGerekli, style: yazi.bodyLarge),
                const SizedBox(height: Bosluk.m),
                const GirisDugmesi(),
              ] else
                for (final (ikon, etiket) in [
                  (
                    Icons.add_location_alt_outlined,
                    context.metinler.katkiYeniMescit
                  ),
                  (Icons.flag_outlined, context.metinler.katkiHataliKayit),
                ])
                  Padding(
                    padding: const EdgeInsets.only(bottom: Bosluk.s),
                    child: OutlinedButton.icon(
                      onPressed: () => _yakinda(context),
                      icon: Icon(ikon),
                      label: Text(etiket),
                    ),
                  ),
              if (girisYapildi) ...[
                const SizedBox(height: Bosluk.s),
                Text(context.metinler.katkiYakinda, style: yazi.bodySmall),
              ],
            ],
          ),
        );
      },),
    );
  }

  void _yakinda(BuildContext context) {
    Navigator.of(context).pop();
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(context.metinler.katkiYakinda)));
  }
}

/// Ortadaki belirgin "Bildir" düğmesi (dolu birincil daire + artı).
///
/// Daire, diğer ikonlarla aynı ikon yuvasına yerleşir ve oradan taşarak çizilir; böylece
/// menü yüksekliği değişmez, dairenin merkezi diğer ikonlarla, yazısı diğer yazılarla aynı
/// hizada kalır. (Yuvadan büyük bir kutu, yazıyı aşağı itip daireyi yukarıda bırakıyordu.)
class _KatkiIkonu extends StatelessWidget {
  const _KatkiIkonu();

  static const _cap = Boyut.bildirDairesi;

  @override
  Widget build(BuildContext context) {
    return SizedBox.square(
      dimension: Boyut.gezinmeIkonu,
      child: OverflowBox(
        maxWidth: _cap,
        maxHeight: _cap,
        child: Container(
          width: _cap,
          height: _cap,
          decoration: const BoxDecoration(
            color: Renkler.birincil,
            shape: BoxShape.circle,
          ),
          child: const Icon(Icons.add, color: Renkler.birincilUstu),
        ),
      ),
    );
  }
}
