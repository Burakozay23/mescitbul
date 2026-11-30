import 'package:material_ui/material_ui.dart';

import '../../../core/l10n/metinler.dart';
import '../../../core/widgets/yer_tutucu_ekran.dart';

class HaritaEkrani extends StatelessWidget {
  const HaritaEkrani({super.key});

  @override
  Widget build(BuildContext context) {
    return const YerTutucuEkran(
      baslik: Metinler.sekmeHarita,
      ikon: Icons.map_outlined,
      aciklama: Metinler.haritaYakinda,
    );
  }
}
