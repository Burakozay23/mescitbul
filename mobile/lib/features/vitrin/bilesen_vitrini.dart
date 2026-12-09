import 'package:material_ui/material_ui.dart';

import '../../core/durum/kayit_durumu.dart';
import '../../core/theme/tema.dart';
import '../../core/widgets/durum_rozeti.dart';
import '../../core/widgets/harita_ignesi.dart';
import '../../core/widgets/temel_bilesenler.dart';
import '../../core/l10n/metinler.dart';

/// Yalnızca geliştirme sürümünde açılan bileşen vitrini (Tasarım Faz 1 onayı için).
/// Gerçek veri kullanmaz; örnek ad ve mesafeler uydurmadır.
class BilesenVitrini extends StatefulWidget {
  const BilesenVitrini({super.key});

  @override
  State<BilesenVitrini> createState() => _BilesenVitriniState();
}

class _BilesenVitriniState extends State<BilesenVitrini> {
  final _seciliSuzgecler = <String>{'Doğrulanmış'};
  KayitDurumu _seciliIgne = KayitDurumu.dogrulandi;

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    return Scaffold(
      appBar: AppBar(title: const Text('Bileşen vitrini')),
      body: ListView(
        padding: const EdgeInsets.all(Bosluk.m),
        children: [
          Text('Durum rozetleri', style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          Wrap(
            spacing: Bosluk.s,
            runSpacing: Bosluk.s,
            children: [
              for (final durum in KayitDurumu.values) DurumRozeti(durum: durum),
            ],
          ),
          const SizedBox(height: Bosluk.l),
          Text('Harita iğneleri', style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          Container(
            padding: const EdgeInsets.all(Bosluk.m),
            decoration: BoxDecoration(
              color: context.tokenlar.haritaZemini,
              borderRadius: BorderRadius.circular(Yaricap.giris),
            ),
            child: Wrap(
              spacing: Bosluk.s,
              runSpacing: Bosluk.m,
              crossAxisAlignment: WrapCrossAlignment.end,
              children: [
                for (final durum in KayitDurumu.values)
                  HaritaIgnesi(
                    durum: durum,
                    secili: durum == _seciliIgne,
                    ad: 'Örnek Çarşı Mescidi',
                    erisimEtiketi:
                        'Örnek Çarşı Mescidi, 180 metre, ${durumEtiketi(durum, context.metinler)}',
                    onTap: () => setState(() => _seciliIgne = durum),
                  ),
                KumeBalonu(sayi: 12, onTap: () {}),
              ],
            ),
          ),
          const SizedBox(height: Bosluk.l),
          Text('Hızlı süzgeçler', style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          Wrap(
            spacing: Bosluk.s,
            runSpacing: Bosluk.s,
            children: [
              for (final (etiket, ikon) in const [
                ('Doğrulanmış', Icons.verified_user_outlined),
                ('Son 30 gün', Icons.history),
                ('Abdesthane', Icons.water_drop_outlined),
              ])
                HizliSuzgecCipi(
                  etiket: etiket,
                  ikon: ikon,
                  secili: _seciliSuzgecler.contains(etiket),
                  onChanged: (secili) => setState(
                    () => secili
                        ? _seciliSuzgecler.add(etiket)
                        : _seciliSuzgecler.remove(etiket),
                  ),
                ),
            ],
          ),
          const SizedBox(height: Bosluk.l),
          Text('Harita düğmeleri', style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          Wrap(
            spacing: Bosluk.s,
            runSpacing: Bosluk.s,
            children: [
              EtiketliYuzenDugme(
                ikon: Icons.tune,
                etiket: 'Filtre',
                rozetSayisi: _seciliSuzgecler.length,
                onPressed: () {},
              ),
              EtiketliYuzenDugme(
                ikon: Icons.view_list_outlined,
                etiket: 'Liste',
                onPressed: () {},
              ),
              EtiketliYuzenDugme(
                ikon: Icons.my_location,
                etiket: 'Konumum',
                onPressed: () {},
              ),
              EtiketliYuzenDugme(
                ikon: Icons.my_location,
                etiket: 'Konum alınıyor',
                yukleniyor: true,
                onPressed: () {},
              ),
            ],
          ),
          const SizedBox(height: Bosluk.l),
          Text('Mescit kartı', style: yazi.titleLarge),
          const SizedBox(height: Bosluk.s),
          const _OrnekKart(
            ad: 'Örnek Çarşı AVM Mescidi',
            altSatir: '-1. kat · Otopark katında, asansörlerin karşısında',
            durum: KayitDurumu.dogrulandi,
            ayrinti: 'Son teyit 3 gün önce · GPS + fotoğraf',
            secili: true,
          ),
          const SizedBox(height: Bosluk.m),
          const _OrnekKart(
            ad: 'Deneme Camii',
            altSatir: 'Cami · Pendik',
            durum: KayitDurumu.henuzDogrulanmadi,
            ayrinti: 'Henüz kimse yerinde bakmadı',
          ),
          const SizedBox(height: Bosluk.xl),
        ],
      ),
    );
  }
}

class _OrnekKart extends StatelessWidget {
  const _OrnekKart({
    required this.ad,
    required this.altSatir,
    required this.durum,
    required this.ayrinti,
    this.secili = false,
  });

  final String ad;
  final String altSatir;
  final KayitDurumu durum;
  final String ayrinti;
  final bool secili;

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    return MescitKarti(
      secili: secili,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            ad,
            style: yazi.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          Text(
            altSatir,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: yazi.bodySmall,
          ),
          const SizedBox(height: Bosluk.sm),
          GuvenSeridi(durum: durum, ayrinti: ayrinti),
          const SizedBox(height: Bosluk.sm),
          Row(
            children: [
              Icon(
                Icons.directions_walk,
                size: Boyut.ikon,
                color: context.tokenlar.metinIkincil,
              ),
              const SizedBox(width: Bosluk.xs),
              Expanded(
                child: Text(
                  '180 m · 2 dk.',
                  softWrap: false,
                  overflow: TextOverflow.fade,
                  style: yazi.titleMedium,
                ),
              ),
            ],
          ),
          const SizedBox(height: Bosluk.sm),
          Row(
            children: [
              Expanded(
                flex: 3,
                child: FilledButton.icon(
                  onPressed: () {},
                  icon: const Icon(Icons.near_me_outlined),
                  label: const Text('Yol tarifi'),
                ),
              ),
              const SizedBox(width: Bosluk.s),
              Expanded(
                flex: 2,
                child: OutlinedButton(
                  onPressed: () {},
                  child: const Text('Detay'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
