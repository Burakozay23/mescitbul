import 'package:material_ui/material_ui.dart';

import '../theme/tema.dart';
import '../../core/l10n/metinler.dart';

/// Haritanın üstünde duran, ikon + yazılı düğme (ör. "Konumum", "Filtre", "Liste").
/// Proje kuralı: hiçbir düğme yalnızca ikon değildir.
class EtiketliYuzenDugme extends StatelessWidget {
  const EtiketliYuzenDugme({
    super.key,
    required this.ikon,
    required this.etiket,
    required this.onPressed,
    this.rozetSayisi,
    this.yukleniyor = false,
  });

  final IconData ikon;
  final String etiket;
  final VoidCallback? onPressed;

  /// Ör. etkin süzgeç sayısı; 0 veya null ise gösterilmez.
  final int? rozetSayisi;

  /// Konum alınırken ikon yerine dönen gösterge.
  final bool yukleniyor;

  @override
  Widget build(BuildContext context) {
    final sayi = rozetSayisi ?? 0;
    return Semantics(
      button: true,
      label: sayi > 0 ? context.metinler.cipEtkin(etiket, '$sayi') : etiket,
      // İçerik birleştirilir; dokunma eylemi ekran okuyucuya ayrıca verilir
      onTap: onPressed,
      excludeSemantics: true,
      // Gölge düğmenin yuvarlak şeklini izler (önceki hâlde dikdörtgen kutuda kırpılıyordu);
      // ince kenarlık haritanın açık zemininde düğmeyi ayırır.
      child: Material(
        color: Renkler.yuzey,
        shape: const StadiumBorder(side: BorderSide(color: Renkler.ayirici)),
        elevation: Golgeler.yuzenYukselti,
        shadowColor: Renkler.metinBirincil.withValues(alpha: 0.35),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          customBorder: const StadiumBorder(),
          onTap: onPressed,
          child: ConstrainedBox(
            constraints: const BoxConstraints(
              minHeight: Boyut.enKucukDokunma,
              minWidth: Boyut.enKucukDokunma,
            ),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (yukleniyor)
                    const SizedBox.square(
                      dimension: Boyut.ikon,
                      child:
                          CircularProgressIndicator(strokeWidth: Cizgi.kalin),
                    )
                  else
                    Icon(ikon, size: Boyut.ikon, color: Renkler.birincil),
                  const SizedBox(width: Bosluk.s),
                  Flexible(
                    child: Text(
                      etiket,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.labelLarge,
                    ),
                  ),
                  if (sayi > 0) ...[
                    const SizedBox(width: Bosluk.s),
                    _SayiRozeti(sayi: sayi),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _SayiRozeti extends StatelessWidget {
  const _SayiRozeti({required this.sayi});

  final int sayi;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(
        minWidth: Boyut.sayiRozeti,
        minHeight: Boyut.sayiRozeti,
      ),
      alignment: Alignment.center,
      padding: const EdgeInsets.symmetric(horizontal: Bosluk.xs + Bosluk.xxs),
      decoration: const ShapeDecoration(
        color: Renkler.birincil,
        shape: StadiumBorder(),
      ),
      child: Text(
        '$sayi',
        style: const TextStyle(
          color: Renkler.birincilUstu,
          fontSize: YaziOlcegi.aciklama,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}

/// Hızlı süzgeç çipi (48 dp). Seçiliyken dolu birincil renk + onay ikonu.
class HizliSuzgecCipi extends StatelessWidget {
  const HizliSuzgecCipi({
    super.key,
    required this.etiket,
    required this.ikon,
    required this.secili,
    required this.onChanged,
  });

  final String etiket;
  final IconData ikon;
  final bool secili;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    final yaziRengi = secili ? Renkler.birincilUstu : Renkler.metinBirincil;
    return Semantics(
      button: true,
      toggled: secili,
      label: etiket,
      onTap: () => onChanged(!secili),
      excludeSemantics: true,
      child: Material(
        color: secili ? Renkler.birincil : Renkler.yuzey,
        shape: StadiumBorder(
          side: BorderSide(
            color: secili ? Renkler.birincil : Renkler.kenarlik,
            width: Cizgi.ince,
          ),
        ),
        child: InkWell(
          customBorder: const StadiumBorder(),
          onTap: () => onChanged(!secili),
          child: ConstrainedBox(
            constraints: const BoxConstraints(
              minHeight: Boyut.cipYuksekligi,
              minWidth: Boyut.enKucukDokunma,
            ),
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: Bosluk.m),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    secili ? Icons.check : ikon,
                    size: Boyut.ikon,
                    color: yaziRengi,
                  ),
                  const SizedBox(width: Bosluk.s),
                  Flexible(
                    child: Text(
                      etiket,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: yaziRengi,
                        fontSize: YaziOlcegi.govde,
                        fontWeight: YaziOlcegi.kritikAgirlik,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// Kart kabuğu: 24 köşe, gölge, iç boşluk. Seçiliyken birincil renkte kenarlık.
class MescitKarti extends StatelessWidget {
  const MescitKarti({super.key, required this.child, this.secili = false});

  final Widget child;
  final bool secili;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(Bosluk.m),
      decoration: BoxDecoration(
        color: Renkler.yuzey,
        borderRadius: BorderRadius.circular(Yaricap.kart),
        boxShadow: Golgeler.kart,
        border: Border.all(
          color: secili ? Renkler.birincil : Colors.transparent,
          width: Cizgi.orta,
        ),
      ),
      child: child,
    );
  }
}
