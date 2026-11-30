/// Arayüz metinleri.
///
/// Geçici çözüm: Phase 4'te Flutter `gen-l10n` (ARB dosyaları) yapısına taşınacak.
/// Kural şimdiden geçerli: ekranlarda metin doğrudan yazılmaz, buradan okunur.
abstract final class Metinler {
  static const uygulamaAdi = 'MescitBul';

  static const sekmeHarita = 'Harita';
  static const sekmeNamazVakitleri = 'Namaz Vakitleri';
  static const sekmeProfil = 'Profil';

  static const haritaYakinda = 'Harita bir sonraki aşamada eklenecek.';
  static const namazVakitleriYakinda =
      'Namaz vakitleri bir sonraki aşamalarda eklenecek.';
  static const profilYakinda =
      'Giriş ve profil bir sonraki aşamalarda eklenecek.';
}
