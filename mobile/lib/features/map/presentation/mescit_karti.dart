import 'package:material_ui/material_ui.dart';

import '../../../core/cografya.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/theme/tema.dart';
import '../../../core/widgets/durum_rozeti.dart';
import '../../../core/widgets/temel_bilesenler.dart';
import '../data/konum_modelleri.dart';

/// Kart şeridindeki mescit kartı: ad → tür/bina · ilçe → durum + mesafe → Yol tarifi / Detay.
class MescitKartOgesi extends StatelessWidget {
  const MescitKartOgesi({
    super.key,
    required this.konum,
    required this.secili,
    required this.kullaniciKonumu,
    required this.onYolTarifi,
    required this.onDetay,
  });

  final KonumOzeti konum;
  final bool secili;
  final ({double enlem, double boylam})? kullaniciKonumu;
  final VoidCallback onYolTarifi;
  final VoidCallback onDetay;

  /// Yazı ölçeğine göre kart yüksekliği (%200'de taşmasın).
  static double yukseklik(BuildContext context) {
    final olcek = MediaQuery.textScalerOf(context).scale(1).clamp(1.0, 2.0);
    return Boyut.kartYuksekligi + (olcek - 1) * Boyut.kartYaziPayi;
  }

  double? get _metre {
    final k = kullaniciKonumu;
    if (k == null) return null;
    return mesafeM(k.enlem, k.boylam, konum.enlem, konum.boylam);
  }

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    final altSatir = [
      konum.binaAdi ?? context.metinler.turEtiketi(konum.ibadetYeriTuru),
      konum.ilce,
    ].join(' · ');
    final metre = _metre;
    final tur = metre == null ? null : ulasimTuru(metre);
    final mesafe = metre == null
        ? null
        : context.metinler.mesafeSure(
            mesafeMetni(metre, context.metinler),
            sureMetni(sureDakikasi(metre), context.metinler),
          );
    final ulasim = switch (tur) {
      UlasimTuru.araba => context.metinler.arabayla,
      _ => context.metinler.yuruyerek,
    };
    return Semantics(
      container: true,
      label: '${konum.ad}, $altSatir, '
          '${mesafe == null ? context.metinler.mesafeIcinIzin : '$mesafe $ulasim'}',
      child: MescitKarti(
        secili: secili,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              konum.ad,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: yazi.titleMedium?.copyWith(fontWeight: FontWeight.w700),
            ),
            // Tür · ilçe solda, mesafe sağda kalın (kritik bilgi); taşarsa tür/ilçe kısalır
            Row(
              children: [
                Expanded(
                  child: Text(
                    altSatir,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: yazi.bodySmall,
                  ),
                ),
                if (mesafe != null) ...[
                  const SizedBox(width: Bosluk.s),
                  Icon(
                    tur == UlasimTuru.araba
                        ? Icons.directions_car
                        : Icons.directions_walk,
                    size: Boyut.ikon,
                    color: context.tokenlar.metinIkincil,
                  ),
                  Text(mesafe, maxLines: 1, style: yazi.titleMedium),
                ],
              ],
            ),
            const SizedBox(height: Bosluk.s),
            Row(
              children: [
                Flexible(
                  child: DurumRozeti(durum: konum.durum, tekSatir: true),
                ),
                if (mesafe == null) ...[
                  const SizedBox(width: Bosluk.sm),
                  Expanded(
                    child: Text(
                      context.metinler.mesafeIcinIzin,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: yazi.bodySmall,
                    ),
                  ),
                ],
              ],
            ),
            const Spacer(),
            Row(
              children: [
                Expanded(
                  flex: 3,
                  child: FilledButton.icon(
                    onPressed: onYolTarifi,
                    icon: const Icon(Icons.near_me_outlined),
                    label: Text(context.metinler.yolTarifi, maxLines: 1),
                  ),
                ),
                const SizedBox(width: Bosluk.s),
                Expanded(
                  flex: 2,
                  child: OutlinedButton(
                    onPressed: onDetay,
                    child: Text(context.metinler.detay, maxLines: 1),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
