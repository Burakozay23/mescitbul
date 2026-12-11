import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/ag/api_istemcisi.dart';
import '../../../core/l10n/metinler.dart';
import '../../../core/theme/tema.dart';
import '../data/google_girisi.dart';
import '../oturum_denetleyici.dart';

/// "Google ile giriş yap" düğmesi. Profil ekranında ve katkı isteminde aynı düğme kullanılır.
class GirisDugmesi extends ConsumerStatefulWidget {
  const GirisDugmesi({super.key, this.girisYapilinca});

  /// Giriş başarılı olunca (ör. açık paneli kapatmak için).
  final VoidCallback? girisYapilinca;

  @override
  ConsumerState<GirisDugmesi> createState() => _GirisDugmesiState();
}

class _GirisDugmesiState extends ConsumerState<GirisDugmesi> {
  bool _suruyor = false;

  Future<void> _girisYap() async {
    final m = context.metinler;
    final mesajlar = ScaffoldMessenger.of(context);
    void goster(String metin) => mesajlar
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(metin)));

    final denetleyici = ref.read(oturumSaglayici.notifier);
    if (!denetleyici.googleHazir) {
      goster(m.girisKapali);
      return;
    }
    setState(() => _suruyor = true);
    try {
      final girdi = await denetleyici.googleIleGiris();
      if (girdi) {
        goster(m.girisYapildiBilgi);
        widget.girisYapilinca?.call();
      }
    } on ApiHatasi catch (hata) {
      goster(hata.mesaj(m));
    } on GoogleGirisHatasi {
      goster(m.girisHatasi);
    } finally {
      if (mounted) setState(() => _suruyor = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final m = context.metinler;
    return FilledButton.icon(
      onPressed: _suruyor ? null : _girisYap,
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(Boyut.dugmeYuksekligi),
      ),
      icon: _suruyor
          ? const SizedBox.square(
              dimension: Boyut.ikon,
              child: CircularProgressIndicator(strokeWidth: Cizgi.orta),
            )
          : const Icon(Icons.login),
      label: Text(_suruyor ? m.girisYapiliyor : m.googleIleGiris),
    );
  }
}
