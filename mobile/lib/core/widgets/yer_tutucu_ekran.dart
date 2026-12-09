import 'package:material_ui/material_ui.dart';

import '../theme/tema.dart';

/// Henüz geliştirilmemiş sekmeler için ortak boş durum ekranı.
class YerTutucuEkran extends StatelessWidget {
  const YerTutucuEkran({
    super.key,
    required this.baslik,
    required this.ikon,
    required this.aciklama,
  });

  final String baslik;
  final IconData ikon;
  final String aciklama;

  @override
  Widget build(BuildContext context) {
    final tema = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(baslik)),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(Bosluk.l),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                ikon,
                size: Boyut.buyukIkon,
                color: tema.colorScheme.primary,
              ),
              const SizedBox(height: Bosluk.m),
              Text(
                aciklama,
                textAlign: TextAlign.center,
                style: tema.textTheme.bodyLarge,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
