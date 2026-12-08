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
| 2 | Veri entegrasyonu (cami ve mescit verilerinin içe aktarılması) | 🟡 Devam ediyor |
| 3 | Backend çekirdeği (yakındaki mescitler, arama, kullanıcı işlemleri) | 🗓 Planlandı |
| 4 | Mobil arayüz: harita ekranı, arama, konum | 🗓 Planlandı |
| 5 | Kullanıcı özellikleri: giriş, öneri ve hata bildirimi | 🗓 Planlandı |
| 6 | Yönetim paneli: moderasyon | 🗓 Planlandı |
| 7 | Namaz vakitleri | 🗓 Planlandı |
| 8 | Güvenlik ve üretim ortamı | 🗓 Planlandı |
| 9 | Google Play yayını | 🗓 Planlandı |

## Şu an çalışanlar

**Altyapı**
- Veritabanı şeması (16 tablo) ve göçler; il/ilçe tohum verisi
- Türkçe karakterlere duyarsız arama için `tr_normalize()` SQL fonksiyonu
- API sağlık uç noktaları (`/api/v1/saglik`, `/api/v1/saglik/hazir`)
- Yönetim panelinde sunucu durumu göstergesi
- Mobil uygulamada üç sekmeli iskelet: Harita · Namaz Vakitleri · Profil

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

**Kalite:** backend'de 237 test (birim + gerçek PostGIS'e karşı entegrasyon), ruff ve mypy
(strict); Flutter widget testleri.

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

## Güvenlik notları

- Şifreler ve API anahtarları depoda bulunmaz; `.env` ve `local.properties` dosyaları git dışındadır.
- Yetki kontrolleri yalnızca sunucu tarafında yapılır.

## Lisans

Tüm hakları saklıdır. Bu depodaki kod incelenebilir, ancak izin alınmadan kopyalanamaz,
dağıtılamaz veya başka projelerde kullanılamaz.
