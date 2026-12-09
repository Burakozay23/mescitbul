import 'package:material_ui/material_ui.dart';

import '../durum/kayit_durumu.dart';
import '../l10n/metinler.dart';
import '../theme/tema.dart';

/// Durum rozeti: ikon + Türkçe etiket (yalnızca renkle anlam iletilmez).
class DurumRozeti extends StatelessWidget {
  const DurumRozeti({super.key, required this.durum, this.tekSatir = false});

  final KayitDurumu durum;

  /// Dar yerlerde (kart) etiket tek satırda kalır, sığmazsa "…" ile kısalır.
  final bool tekSatir;

  @override
  Widget build(BuildContext context) {
    final stil = durumStili(durum);
    final etiket = durumEtiketi(durum, context.metinler);
    return Semantics(
      label: etiket,
      excludeSemantics: true,
      child: Container(
        constraints: const BoxConstraints(minHeight: Boyut.rozetYuksekligi),
        padding: const EdgeInsets.symmetric(
          horizontal: Bosluk.sm,
          vertical: Bosluk.xs,
        ),
        decoration: ShapeDecoration(
          color: stil.zemin,
          shape: StadiumBorder(
            side: BorderSide(color: stil.halka, width: Cizgi.ince),
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(stil.ikon, size: Boyut.ikon, color: stil.halka),
            const SizedBox(width: Bosluk.s),
            Flexible(
              child: Text(
                etiket,
                maxLines: tekSatir ? 1 : null,
                overflow: tekSatir ? TextOverflow.ellipsis : null,
                style: TextStyle(
                  color: stil.metin,
                  fontSize: YaziOlcegi.aciklama,
                  fontWeight: YaziOlcegi.kritikAgirlik,
                  height: 1.4,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Kartın içindeki güven şeridi: durum + ikinci satır (son teyit, onay, bildirim notu).
class GuvenSeridi extends StatelessWidget {
  const GuvenSeridi({super.key, required this.durum, required this.ayrinti});

  final KayitDurumu durum;
  final String ayrinti;

  @override
  Widget build(BuildContext context) {
    final stil = durumStili(durum);
    final etiket = durumEtiketi(durum, context.metinler);
    return Semantics(
      label: context.metinler.rozetErisim(etiket, ayrinti),
      excludeSemantics: true,
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(Bosluk.sm),
        decoration: BoxDecoration(
          color: stil.zemin,
          borderRadius: BorderRadius.circular(Yaricap.giris),
          border: Border.all(color: stil.halka, width: Cizgi.ince),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(stil.ikon, size: Boyut.ikon, color: stil.halka),
                const SizedBox(width: Bosluk.s),
                Expanded(
                  child: Text(
                    etiket,
                    style: TextStyle(
                      color: stil.metin,
                      fontSize: YaziOlcegi.govde,
                      fontWeight: FontWeight.w700,
                      height: 1.4,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: Bosluk.xs),
            Text(
              ayrinti,
              style: TextStyle(
                color: stil.metin,
                fontSize: YaziOlcegi.aciklama,
                height: 1.45,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
