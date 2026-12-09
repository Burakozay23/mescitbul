import 'package:material_ui/material_ui.dart';

import '../../../core/l10n/metinler.dart';
import '../../../core/widgets/yer_tutucu_ekran.dart';

class NamazVakitleriEkrani extends StatelessWidget {
  const NamazVakitleriEkrani({super.key});

  @override
  Widget build(BuildContext context) {
    return YerTutucuEkran(
      baslik: context.metinler.sekmeNamazVakitleri,
      ikon: Icons.schedule_outlined,
      aciklama: context.metinler.namazVakitleriYakinda,
    );
  }
}
