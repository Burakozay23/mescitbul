import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/ag/api_istemcisi.dart';
import '../../../core/cografya.dart';
import '../../../core/durum/kayit_durumu.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/map/tesis_ikonlari.dart';
import '../../../core/theme/tema.dart';
import '../../../core/widgets/durum_rozeti.dart';
import '../../map/data/konum_deposu.dart';
import '../../map/data/konum_modelleri.dart';
import '../../map/presentation/yol_tarifi.dart';

/// Mescit detay ekranı.
///
/// Kartta zaten bilinen bilgiler (ad, tür, durum, mesafe, Yol tarifi) hemen görünür;
/// adres, kat, tarif ve olanaklar `/konumlar/{id}` yanıtı gelince altına eklenir.
class DetayEkrani extends ConsumerWidget {
  const DetayEkrani({super.key, required this.ozet, this.kullaniciKonumu});

  final KonumOzeti ozet;
  final ({double enlem, double boylam})? kullaniciKonumu;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final detay = ref.watch(konumDetayiSaglayici(ozet.id));
    final altSatir = [
      ozet.binaAdi ?? m.turEtiketi(ozet.ibadetYeriTuru),
      ozet.ilce,
    ].join(' · ');

    return Scaffold(
      backgroundColor: Renkler.arkaPlan,
      appBar: AppBar(
        backgroundColor: Renkler.yuzey,
        automaticallyImplyLeading: false,
        titleSpacing: Bosluk.s,
        title: TextButton.icon(
          onPressed: () => Navigator.of(context).pop(),
          icon: const Icon(Icons.arrow_back),
          label: Text(m.geri),
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(Bosluk.m),
        children: [
          Semantics(
            header: true,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Padding(
                  padding: const EdgeInsets.only(top: Bosluk.xs),
                  child: Icon(
                    tesisIkonu(ozet.tesisTuru),
                    color: Renkler.birincil,
                    size: Boyut.durumIkonu,
                  ),
                ),
                const SizedBox(width: Bosluk.sm),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(ozet.ad, style: yazi.headlineSmall),
                      Text(altSatir, style: yazi.bodyLarge),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: Bosluk.m),
          GuvenSeridi(
            durum: ozet.durum,
            ayrinti: durumAciklamasi(ozet.durum, m),
          ),
          const SizedBox(height: Bosluk.m),
          _MesafeVeTarif(ozet: ozet, kullaniciKonumu: kullaniciKonumu),
          const SizedBox(height: Bosluk.l),
          ...switch (detay) {
            AsyncData(:final value) => _ayrintilar(context, value),
            AsyncError(:final error) => [
                _Hata(
                  mesaj: error is ApiHatasi
                      ? error.mesaj(m)
                      : m.hataBilinmeyen(m.yanitYok),
                  onTekrar: () => ref.invalidate(konumDetayiSaglayici(ozet.id)),
                ),
              ],
            _ => [
                const Padding(
                  padding: EdgeInsets.all(Bosluk.l),
                  child: Center(child: CircularProgressIndicator()),
                ),
              ],
          },
          const SizedBox(height: Bosluk.l),
          OutlinedButton.icon(
            // Bildirim akışı Faz 5F'de; şimdilik "yakında" denir
            onPressed: () => ScaffoldMessenger.of(context)
              ..hideCurrentSnackBar()
              ..showSnackBar(SnackBar(content: Text(m.katkiYakinda))),
            icon: const Icon(Icons.flag_outlined),
            label: Text(m.katkiHataliKayit),
          ),
        ],
      ),
    );
  }

  List<Widget> _ayrintilar(BuildContext context, KonumDetayi d) {
    final m = context.metinler;
    final adres = [
      if (d.adres != null) d.adres!,
      if (d.adres == null && d.ozet.mahalle != null) d.ozet.mahalle!,
      if (d.adres == null) '${d.ozet.ilce} / ${d.il}',
    ].join(', ');
    final nasil = [
      if (d.ozet.binaAdi != null) (m.detayBina, d.ozet.binaAdi!),
      if (d.kat != null) (m.detayKat, d.kat!),
      if (d.tarif != null) (m.detayTarif, d.tarif!),
    ];
    final olanaklar = [
      for (final o in d.ozellikDegerleri)
        if (o.veriTipi == 'evet_hayir' && o.deger is bool) o,
    ];
    return [
      _Bolum(
        baslik: m.detayAdres,
        children: [Text(adres, style: Theme.of(context).textTheme.bodyLarge)],
      ),
      if (nasil.isNotEmpty)
        _Bolum(
          baslik: m.detayNasilBulunur,
          children: [
            for (final (etiket, deger) in nasil)
              _EtiketliSatir(etiket: etiket, deger: deger),
          ],
        ),
      if (d.aciklama != null)
        _Bolum(
          baslik: m.detayAciklama,
          children: [
            Text(d.aciklama!, style: Theme.of(context).textTheme.bodyLarge),
          ],
        ),
      _Bolum(
        baslik: m.detayOlanaklar,
        children: olanaklar.isEmpty
            ? [
                Text(
                  m.detayOlanakYok,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ]
            : [for (final o in olanaklar) _OlanakSatiri(ozellik: o)],
      ),
    ];
  }
}

class _MesafeVeTarif extends StatelessWidget {
  const _MesafeVeTarif({required this.ozet, required this.kullaniciKonumu});

  final KonumOzeti ozet;
  final ({double enlem, double boylam})? kullaniciKonumu;

  @override
  Widget build(BuildContext context) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final k = kullaniciKonumu;
    final metre =
        k == null ? null : mesafeM(k.enlem, k.boylam, ozet.enlem, ozet.boylam);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (metre != null)
          Padding(
            padding: const EdgeInsets.only(bottom: Bosluk.s),
            child: Row(
              children: [
                Icon(
                  ulasimTuru(metre) == UlasimTuru.araba
                      ? Icons.directions_car
                      : Icons.directions_walk,
                  color: Renkler.metinIkincil,
                ),
                const SizedBox(width: Bosluk.s),
                Expanded(
                  child: Text(
                    m.mesafeSure(
                      mesafeMetni(metre, m),
                      sureMetni(sureDakikasi(metre), m),
                    ),
                    style: yazi.titleMedium,
                  ),
                ),
              ],
            ),
          )
        else
          Padding(
            padding: const EdgeInsets.only(bottom: Bosluk.s),
            child: Text(m.mesafeIcinIzin, style: yazi.bodyMedium),
          ),
        FilledButton.icon(
          onPressed: () async {
            final acildi = await yolTarifiAc(ozet, kullaniciKonumu);
            if (!acildi && context.mounted) {
              ScaffoldMessenger.of(context)
                ..hideCurrentSnackBar()
                ..showSnackBar(SnackBar(content: Text(m.yolTarifiAcilamadi)));
            }
          },
          icon: const Icon(Icons.near_me_outlined),
          label: Text(m.yolTarifi),
        ),
      ],
    );
  }
}

class _Bolum extends StatelessWidget {
  const _Bolum({required this.baslik, required this.children});

  final String baslik;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: Bosluk.l),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Semantics(
            header: true,
            child: Text(baslik, style: Theme.of(context).textTheme.titleMedium),
          ),
          const SizedBox(height: Bosluk.s),
          ...children,
        ],
      ),
    );
  }
}

class _EtiketliSatir extends StatelessWidget {
  const _EtiketliSatir({required this.etiket, required this.deger});

  final String etiket;
  final String deger;

  @override
  Widget build(BuildContext context) {
    final yazi = Theme.of(context).textTheme;
    return Padding(
      padding: const EdgeInsets.only(bottom: Bosluk.xs),
      child: Text.rich(
        TextSpan(
          children: [
            TextSpan(
              text: '$etiket: ',
              style: yazi.bodyLarge?.copyWith(fontWeight: FontWeight.w600),
            ),
            TextSpan(text: deger, style: yazi.bodyLarge),
          ],
        ),
      ),
    );
  }
}

/// Olanak satırı: ikon + ad + "Var"/"Yok" yazısı (anlam yalnızca ikonla verilmez).
class _OlanakSatiri extends StatelessWidget {
  const _OlanakSatiri({required this.ozellik});

  final OzellikDegeri ozellik;

  @override
  Widget build(BuildContext context) {
    final m = context.metinler;
    final yazi = Theme.of(context).textTheme;
    final var_ = ozellik.deger == true;
    final durum = var_ ? m.ozellikVar : m.ozellikYok;
    return Semantics(
      label: m.ozellikDurumu(ozellik.etiket, durum),
      excludeSemantics: true,
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: Boyut.enKucukDokunma),
        child: Row(
          children: [
            Icon(
              var_ ? Icons.check_circle_outline : Icons.remove_circle_outline,
              color: var_ ? Renkler.basari : Renkler.metinIkincil,
            ),
            const SizedBox(width: Bosluk.sm),
            Expanded(child: Text(ozellik.etiket, style: yazi.bodyLarge)),
            const SizedBox(width: Bosluk.s),
            Text(
              durum,
              style: yazi.bodyLarge?.copyWith(
                fontWeight: FontWeight.w600,
                color: var_ ? Renkler.basari : Renkler.metinIkincil,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Hata extends StatelessWidget {
  const _Hata({required this.mesaj, required this.onTekrar});

  final String mesaj;
  final VoidCallback onTekrar;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const Icon(
          Icons.cloud_off,
          size: Boyut.durumIkonu,
          color: Renkler.metinIkincil,
        ),
        const SizedBox(height: Bosluk.s),
        Text(
          mesaj,
          textAlign: TextAlign.center,
          style: Theme.of(context).textTheme.bodyLarge,
        ),
        const SizedBox(height: Bosluk.m),
        FilledButton(
          onPressed: onTekrar,
          child: Text(context.metinler.tekrarDene),
        ),
      ],
    );
  }
}

/// Detay ekranını haritanın ve alt menünün üstünde açar.
Future<void> detayiAc(
  BuildContext context,
  KonumOzeti ozet,
  ({double enlem, double boylam})? kullaniciKonumu,
) =>
    Navigator.of(context, rootNavigator: true).push(
      MaterialPageRoute<void>(
        builder: (_) =>
            DetayEkrani(ozet: ozet, kullaniciKonumu: kullaniciKonumu),
      ),
    );
