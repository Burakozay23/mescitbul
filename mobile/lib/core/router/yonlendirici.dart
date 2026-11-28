import 'package:go_router/go_router.dart';

import '../../features/map/presentation/harita_ekrani.dart';
import '../../features/prayer_times/presentation/namaz_vakitleri_ekrani.dart';
import '../../features/profile/presentation/profil_ekrani.dart';
import '../widgets/ana_iskelet.dart';

abstract final class Rotalar {
  static const harita = '/harita';
  static const namazVakitleri = '/namaz-vakitleri';
  static const profil = '/profil';
}

/// Üç sekmeli ana yapı. Her sekme kendi gezinme yığınını korur (StatefulShellRoute):
/// kullanıcı Profil'den Harita'ya dönünce haritanın konumu ve açık sayfaları kaybolmaz.
GoRouter yonlendiriciOlustur() {
  return GoRouter(
    initialLocation: Rotalar.harita,
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (context, state, kabuk) => AnaIskelet(kabuk: kabuk),
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Rotalar.harita,
                builder: (context, state) => const HaritaEkrani(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Rotalar.namazVakitleri,
                builder: (context, state) => const NamazVakitleriEkrani(),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: Rotalar.profil,
                builder: (context, state) => const ProfilEkrani(),
              ),
            ],
          ),
        ],
      ),
    ],
  );
}
