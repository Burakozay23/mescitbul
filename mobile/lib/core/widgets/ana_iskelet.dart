import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../l10n/metinler.dart';

/// Alt gezinme çubuğu olan ana iskelet: Harita · Namaz Vakitleri · Profil
class AnaIskelet extends StatelessWidget {
  const AnaIskelet({super.key, required this.kabuk});

  final StatefulNavigationShell kabuk;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: kabuk,
      bottomNavigationBar: NavigationBar(
        selectedIndex: kabuk.currentIndex,
        // Aynı sekmeye tekrar dokunulursa o sekmenin başına döner
        onDestinationSelected: (indeks) => kabuk.goBranch(
          indeks,
          initialLocation: indeks == kabuk.currentIndex,
        ),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.map_outlined),
            selectedIcon: Icon(Icons.map),
            label: Metinler.sekmeHarita,
          ),
          NavigationDestination(
            icon: Icon(Icons.schedule_outlined),
            selectedIcon: Icon(Icons.schedule),
            label: Metinler.sekmeNamazVakitleri,
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person),
            label: Metinler.sekmeProfil,
          ),
        ],
      ),
    );
  }
}
