# MescitBul

> 🚧 **Yapım aşamasında.** Bu proje aktif olarak geliştiriliyor; henüz yayınlanmış bir sürümü yok.
> Aşağıdaki özelliklerin bir kısmı planlama aşamasındadır (bkz. [Yol haritası](#yol-haritası)).

İstanbul'daki cami ve mescitleri — özellikle AVM, metro, Marmaray, kütüphane, üniversite ve kamu
binaları içindekileri — harita üzerinden keşfettiren mobil uygulama. İlk hedef şehir İstanbul'dur;
il ve ilçeler veritabanından geldiği için uygulama başka şehirlere genişletilebilecek şekilde
tasarlanmıştır.

## Proje yapısı

| Klasör | İçerik |
|---|---|
| `mobile/` | Mobil uygulama: Flutter · Riverpod · GoRouter |
| `backend/` | API: Python · FastAPI · Pydantic · SQLAlchemy 2 · Alembic |
| `admin/` | Yönetim paneli: React · TypeScript · Vite · Mantine |
| `infrastructure/` | Docker yardımcı dosyaları |

Veritabanı: PostgreSQL 16 + PostGIS 3.4 (konum sorguları için). Harita: Google Maps.

## Yol haritası

| Aşama | Konu | Durum |
|---|---|---|
| 0 | Analiz ve mimari | ✅ Tamamlandı |
| 0.5 | Harita sağlayıcısı karşılaştırması (Google Maps / Mapbox) | ✅ Tamamlandı — Google Maps seçildi |
| 1 | Yerel altyapı: veritabanı şeması, API iskeleti, panel ve mobil iskelet | ✅ Tamamlandı |
| 2 | Veri entegrasyonu (cami ve mescit verilerinin içe aktarılması) | ✅ Tamamlandı |
| 3 | Backend çekirdeği (yakındaki mescitler, arama, kullanıcı işlemleri) | ✅ Tamamlandı |
| 4 | Mobil arayüz: harita ekranı, arama, konum | ✅ Tamamlandı |
| 5 | Kullanıcı özellikleri: giriş, öneri ve hata bildirimi | 🟡 Sürüyor (detay, süzgeçler ve giriş hazır) |
| 6 | Yönetim paneli: moderasyon | 🗓 Planlandı |
| 7 | Namaz vakitleri | 🗓 Planlandı |
| 8 | Güvenlik ve üretim ortamı | 🗓 Planlandı |
| 9 | Google Play yayını | 🗓 Planlandı |

## Şu an çalışanlar

**Altyapı**
- Veritabanı şeması (16 tablo) ve göçler; il/ilçe tohum verisi
- Türkçe karakterlere duyarsız arama için `tr_normalize()` SQL fonksiyonu
- API sağlık uç noktaları (`/api/v1/saglik`, `/api/v1/saglik/hazir`)
- Konum API'si: yakındakiler (mesafeyle), haritada görünen alan (en fazla 500, köşegen ≤ 50 km),
  Türkçe karakterden bağımsız ve yazım hatasına toleranslı arama, detay, il/ilçe araması,
  tür/tesis/özellik süzgeçleri; hatalar RFC 9457 (`application/problem+json`) biçiminde
- Google ile giriş: Google kimlik belgesi sunucuda doğrulanır (imza, alıcı, yayıncı, süre);
  15 dakikalık erişim kartı ve her kullanımda yenilenen 90 günlük yenileme kartı; yenileme
  kartı yalnızca özetiyle saklanır, eski kart yeniden kullanılırsa o girişin bütün kartları
  iptal edilir; rol ve hesap durumu her istekte veritabanından okunur
- Yönetim panelinde sunucu durumu göstergesi

**Mobil uygulama** (Android'de gerçek cihazda denendi)
- Google haritasında camiler ve mescitler; iğnenin içinde yerin türü (cami, metro, Marmaray…),
  üst üste binenler sayılı kümelerde toplanır
- Alttaki kaydırılabilir kartlarda ad, ilçe, doğrulama durumu ve mesafe/süre
  (2 km'ye kadar yürüyerek, üstünde arabayla yaklaşık); "Yol tarifi" Google Haritalar'ı açar
- Arama: cami, mescit, istasyon ya da semt adı (Türkçe karakter yazmadan da bulur); semt
  seçilince harita o semte sığar; yakındaki metro/Marmaray mescitleri için hızlı aramalar
- Konum izni yoksa uygulama çalışmaya devam eder; her ağ ekranında yükleniyor/boş/hata hâli
- Kadınlar bölümü, engelli girişi ve yalnızca mescit süzgeçleri; tür, olanak ve bulunduğu yer
  seçimli süzgeç paneli
- Mescit detay ekranı: adres, nasıl bulunur, olanaklar (var/yok yazılı), doğrulama açıklaması
- Google ile bir kez giriş: kullanıcı kendisi çıkmadıkça oturum kapanmaz (kartlar sessizce
  yenilenir, gerekirse Google ile sessizce yeniden girilir); kartlar telefonun şifreli
  deposunda; giriş yapmadan harita ve arama tamamen kullanılabilir, katkı için giriş istenir
- Profil ekranında OpenStreetMap atfı
- Yaşlı kullanıcılar düşünülerek: en az 48 dp dokunma alanları, her düğmede yazılı etiket,
  yüksek kontrast, %200 yazı boyutunda taşma testi
- Tüm arayüz metinleri tek bir Türkçe sözlük dosyasında (ARB); renk ve ölçüler tasarım
  değerlerinden

**Veri hattı** (her adım tekrar çalıştırılabilir, çift kayıt üretmez, ham veriyi saklar)
1. **İçe aktarma:** dış kaynaktan cami listesi; sayfalı ve nazik indirme, Türkçe ad
   normalleştirme, kullanıcı düzeltmelerini ezmeyen eşitleme ve sorun raporu.
2. **Koordinat eşleştirme:** OpenStreetMap ilçe/mahalle sınırları ve ibadet yeri noktalarıyla
   mahalle + ad benzerliği; her koordinata 0–100 güven puanı verilir, belirsiz durumda eşleştirme
   yapılmaz.
3. **Adres ile koordinat:** eşleşmeyen kayıtların adresi kendi barındırdığımız geokodlayıcıyla
   (Nominatim) noktaya çevrilir ve yakındaki, adı benzeyen OSM camisi aranır.
4. **İstasyon mescitleri:** metro ve Marmaray istasyonlarındaki mescitler; konum, aynı adlı ve
   aynı türdeki (metro/tren) OSM istasyon noktasından, gerekirse hattaki komşu duraklara
   bakılarak bulunur.
5. **Yayın:** yalnızca güven eşiğini geçen ve kontrol edilen kayıtlar haritada görünür; her
   yayın silinemeyen denetim kaydına yazılır ve geri alınabilir.

Geliştirme veritabanında şu an **2.118** yer haritada görünür durumda (2.081 cami/mescit +
37 istasyon mescidi).

**Kalite:** backend'de 307 test (birim + gerçek PostGIS'e karşı entegrasyon), ruff ve mypy
(strict); mobilde 88 widget/birim testi, `flutter analyze` temiz.

Harita verisi: © OpenStreetMap katkıcıları (ODbL).

## Gereksinimler

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.12 veya üstü
- Node.js 22 veya üstü
- Flutter SDK (kararlı sürüm) ve Android SDK

## Kurulum

Komutlar PowerShell içindir; proje kök klasöründen çalıştırın.

### 1. Ortam değişkenleri

```powershell
Copy-Item .env.example .env
# .env dosyasında POSTGRES_PASSWORD ve VERITABANI_URL içindeki şifreyi değiştirin
```

### 2. Veritabanı

```powershell
docker compose up -d
docker compose ps        # "healthy" görünmeli
```

`infrastructure/docker/veritabani/init` içindeki betik, konteyner ilk kez oluşturulurken testler
için ayrı bir `mescitbul_test` veritabanı açar.

İsteğe bağlı: adres ile koordinat bulma adımı için kendi geokodlayıcımız (ilk açılışta İstanbul
verisini indirip içe aktarır, uzun sürer):

```powershell
docker compose --profile geokod up -d geokodlayici
```

### 3. Backend

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[gelistirme]"

alembic upgrade head                      # tabloları ve tohum verisini kurar
uvicorn app.main:uygulama --reload        # http://localhost:8000/docs
```

Testler ve statik analiz:

```powershell
$env:TEST_VERITABANI_URL = "postgresql+psycopg://mescitbul:<şifre>@127.0.0.1:5432/mescitbul_test"
pytest
ruff check .
ruff format --check .
mypy app scripts tests
```

### 4. Yönetim paneli

```powershell
cd admin
Copy-Item .env.example .env
npm install
npm run dev            # http://localhost:5173
```

### 5. Mobil uygulama

```powershell
cd mobile
flutter pub get
flutter test
flutter run            # bağlı Android cihaz veya emülatör
```

Google ile giriş için Google Cloud'da bir Android OAuth istemcisi (paket adı + imza SHA-1) ve
bir Web OAuth istemcisi gerekir. Web istemcisinin kimliği backend'de `.env` içindeki
`GOOGLE_ISTEMCI_KIMLIKLERI` değerine yazılır ve uygulamaya derlemede verilir:

```powershell
flutter run --dart-define=GOOGLE_SUNUCU_ISTEMCI_KIMLIGI=<web-istemci-kimligi>
```

Verilmezse uygulama giriş yapmadan çalışır; giriş düğmesi "henüz açık değil" der.

## Güvenlik notları

- Şifreler ve API anahtarları depoda bulunmaz; `.env` ve `local.properties` dosyaları git dışındadır.
- Yetki kontrolleri yalnızca sunucu tarafında yapılır.

## Lisans

Tüm hakları saklıdır. Bu depodaki kod incelenebilir, ancak izin alınmadan kopyalanamaz,
dağıtılamaz veya başka projelerde kullanılamaz.
