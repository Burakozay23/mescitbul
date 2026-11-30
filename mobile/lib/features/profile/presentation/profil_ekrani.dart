import 'package:material_ui/material_ui.dart';

import '../../../core/l10n/metinler.dart';
import '../../../core/widgets/yer_tutucu_ekran.dart';

class ProfilEkrani extends StatelessWidget {
  const ProfilEkrani({super.key});

  @override
  Widget build(BuildContext context) {
    return const YerTutucuEkran(
      baslik: Metinler.sekmeProfil,
      ikon: Icons.person_outline,
      aciklama: Metinler.profilYakinda,
    );
  }
}
