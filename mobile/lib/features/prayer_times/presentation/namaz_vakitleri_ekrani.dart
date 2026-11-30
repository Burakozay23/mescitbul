import 'package:material_ui/material_ui.dart';

import '../../../core/l10n/metinler.dart';
import '../../../core/widgets/yer_tutucu_ekran.dart';

class NamazVakitleriEkrani extends StatelessWidget {
  const NamazVakitleriEkrani({super.key});

  @override
  Widget build(BuildContext context) {
    return const YerTutucuEkran(
      baslik: Metinler.sekmeNamazVakitleri,
      ikon: Icons.schedule_outlined,
      aciklama: Metinler.namazVakitleriYakinda,
    );
  }
}
