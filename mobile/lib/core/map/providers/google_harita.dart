import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:material_ui/material_ui.dart';

import '../harita_turleri.dart';

/// Google Maps uygulaması (K1). Projede Google'a özgü harita kodu yalnızca bu dosyadadır.
Widget googleHaritaOlustur(HaritaParametreleri p) => _GoogleHarita(p);

class _GoogleHarita extends StatelessWidget {
  const _GoogleHarita(this.p);

  final HaritaParametreleri p;

  @override
  Widget build(BuildContext context) {
    return GoogleMap(
      initialCameraPosition: CameraPosition(
        target: LatLng(p.baslangic.enlem, p.baslangic.boylam),
        zoom: p.baslangicYakinligi,
      ),
      markers: {
        for (final i in p.isaretciler)
          Marker(
            markerId: MarkerId(i.kimlik),
            position: LatLng(i.nokta.enlem, i.nokta.boylam),
            icon: _simge(i),
            anchor: i.capa,
            zIndexInt: i.katman,
            consumeTapEvents: true,
            onTap: i.onTap,
          ),
      },
      // Dükkân, kafe, restoran gibi işletme simgeleri gizlenir; ekran sade kalır ve
      // mescit iğneleri öne çıkar. Okul, park gibi yön bulmaya yarayan yerler kalır.
      style: _sadeHaritaStili,
      myLocationEnabled: p.kullaniciKonumunuGoster,
      // Konum, yakınlaştırma ve araç çubuğu düğmeleri bizim (yazılı) düğmelerimizle verilir
      myLocationButtonEnabled: false,
      zoomControlsEnabled: false,
      mapToolbarEnabled: false,
      compassEnabled: false,
      padding: p.dolgu,
      onMapCreated: (c) => p.onHazir(_GoogleDenetleyici(c)),
      onCameraIdle: p.onKameraDurdu,
    );
  }
}

/// Aynı resim baytları için hep aynı simge nesnesi.
///
/// Eklenti bir iğnenin değişip değişmediğine simgeyi nesne kimliğiyle karşılaştırarak bakar.
/// Her çizimde yeni simge üretilirse ekran her yenilendiğinde (ör. yükleme göstergesi
/// dönerken) bütün iğnelerin resmi Google haritasına yeniden gönderilir. Bu yoğun değişim
/// Android'de iğnelerin bozuk çizilmesine yol açabiliyor. Resim baytları zaten önbellekte
/// tutulduğu için (IgneResimleri) burada baytların kimliğine bağlamak yeterli.
final _simgeler = Expando<BitmapDescriptor>('igne simgesi');

BitmapDescriptor _simge(HaritaIsaretcisi i) =>
    _simgeler[i.resim] ??= BitmapDescriptor.bytes(
      i.resim,
      width: i.boyut.width,
      height: i.boyut.height,
    );

class _GoogleDenetleyici implements HaritaDenetleyicisi {
  _GoogleDenetleyici(this._c);

  final GoogleMapController _c;

  @override
  Future<void> git(HaritaNoktasi nokta, {double? yakinlik}) {
    final hedef = LatLng(nokta.enlem, nokta.boylam);
    return _c.animateCamera(
      yakinlik == null
          ? CameraUpdate.newLatLng(hedef)
          : CameraUpdate.newLatLngZoom(hedef, yakinlik),
    );
  }

  @override
  Future<HaritaSinirlari> gorunenAlan() async {
    final b = await _c.getVisibleRegion();
    return HaritaSinirlari(
      bati: b.southwest.longitude,
      guney: b.southwest.latitude,
      dogu: b.northeast.longitude,
      kuzey: b.northeast.latitude,
    );
  }

  @override
  Future<double> yakinlik() => _c.getZoomLevel();
}

const _sadeHaritaStili = '''
[
  {"featureType": "poi.business", "stylers": [{"visibility": "off"}]},
  {"featureType": "poi.attraction", "elementType": "labels.icon", "stylers": [{"visibility": "off"}]}
]
''';
