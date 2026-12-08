"""OSM sınırlarının ve noktalarının veritabanı işlemleri (PostGIS)."""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

# Yol parçalarından (MULTILINESTRING) kapalı alan kurar; geçersiz geometriyi onarır ve
# yalnızca çokgen parçalarını tutar. Kurulamazsa NULL döner.
# Sorgulara f-string ile yalnızca bu SABİT ifade eklenir; tüm değerler (:wkt, :ad, ...)
# parametre olarak gönderilir. Bu yüzden aşağıdaki S608 uyarıları yanlış alarmdır.
_ALAN_IFADESI = (
    "ST_Multi(ST_CollectionExtract(ST_MakeValid(ST_BuildArea(ST_GeomFromText(:wkt, 4326))), 3))"
)


@dataclass(frozen=True)
class NoktaKonumu:
    ilce_id: uuid.UUID | None
    mahalle_id: uuid.UUID | None
    mahalle_adi: str | None


class OsmDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def ilce_sinirini_yaz(self, ilce_id: uuid.UUID, wkt: str) -> bool:
        """Sınırı yazar; alan kurulamadıysa (açık halka vb.) False döner, mevcut sınıra dokunmaz."""
        sonuc = self._oturum.execute(
            text(
                f"UPDATE ilceler SET sinir = yeni.g FROM (SELECT {_ALAN_IFADESI} AS g) yeni "  # noqa: S608
                "WHERE ilceler.id = :ilce_id AND yeni.g IS NOT NULL AND NOT ST_IsEmpty(yeni.g) "
                "RETURNING ilceler.id"
            ),
            {"wkt": wkt, "ilce_id": ilce_id},
        ).first()
        return sonuc is not None

    def mahalle_yaz(self, il_id: int, ad: str, osm_kimligi: int, wkt: str) -> str:
        """Mahalleyi ekler/günceller. Dönüş: 'yazildi', 'geometri_kurulamadi', 'ilce_bulunamadi'.

        İlçe, mahalle alanının içindeki bir noktanın (ST_PointOnSurface) hangi ilçe sınırında
        kaldığına bakılarak bulunur; aynı adlı mahalleler farklı ilçelerde olabilir.
        """
        satir = self._oturum.execute(
            text(
                f"WITH alan AS (SELECT {_ALAN_IFADESI} AS g) "  # noqa: S608
                "SELECT alan.g IS NOT NULL AND NOT ST_IsEmpty(alan.g) AS gecerli, "
                "(SELECT i.id FROM ilceler i WHERE i.il_id = :il_id AND i.sinir IS NOT NULL "
                " AND ST_Contains(i.sinir, ST_PointOnSurface(alan.g)) LIMIT 1) AS ilce_id "
                "FROM alan"
            ),
            {"wkt": wkt, "il_id": il_id},
        ).one()
        if not satir.gecerli:
            return "geometri_kurulamadi"
        if satir.ilce_id is None:
            return "ilce_bulunamadi"
        self._oturum.execute(
            text(
                "INSERT INTO mahalleler (il_id, ilce_id, ad, osm_kimligi, sinir) "  # noqa: S608
                f"VALUES (:il_id, :ilce_id, :ad, :osm, {_ALAN_IFADESI}) "
                "ON CONFLICT (osm_kimligi) DO UPDATE SET "
                "il_id = EXCLUDED.il_id, ilce_id = EXCLUDED.ilce_id, ad = EXCLUDED.ad, "
                "sinir = EXCLUDED.sinir"
            ),
            {"il_id": il_id, "ilce_id": satir.ilce_id, "ad": ad, "osm": osm_kimligi, "wkt": wkt},
        )
        return "yazildi"

    def eslestirilebilir_konumlar(self, il_id: int) -> list[Any]:
        """Koordinatı otomatik eşleştirmeye açık cami listesi konumları.

        Kullanıcı GPS'i veya yönetici tarafından girilmiş, yayınlanmış (dogrulandi) ya da geom
        alanı kilitli konumlara dokunulmaz.
        """
        return list(
            self._oturum.execute(
                text(
                    "SELECT k.id AS konum_id, dk.dis_kimlik, k.ad, k.ilce_id, k.mahalle, k.adres, "
                    "i.ad AS ilce_adi "
                    "FROM konumlar k "
                    "JOIN dis_kaynak_kayitlari dk "
                    "  ON dk.konum_id = k.id AND dk.kaynak = 'cami_listesi' "
                    "JOIN ilceler i ON i.id = k.ilce_id "
                    "WHERE k.il_id = :il_id AND k.durum = 'aktif' "
                    "AND (k.koordinat_yontemi IS NULL OR k.koordinat_yontemi = 'osm_eslesme') "
                    "AND k.koordinat_durumu <> 'dogrulandi' "
                    "AND NOT ('geom' = ANY(k.kilitli_alanlar))"
                ),
                {"il_id": il_id},
            )
        )

    def osm_adaylari(self, il_id: int) -> list[Any]:
        """Eşleştirmeye katılacak OSM noktaları: adlı, cemevi olmayan, ilçesi bilinen."""
        return list(
            self._oturum.execute(
                text(
                    "SELECT dis_kimlik, normalize_veri->>'ad' AS ad, "
                    "normalize_veri->>'ilce_id' AS ilce_id, "
                    "normalize_veri->>'mahalle_adi' AS mahalle, "
                    "(normalize_veri->>'enlem')::float AS enlem, "
                    "(normalize_veri->>'boylam')::float AS boylam, "
                    "normalize_veri->>'osm_adresi' AS osm_adresi "
                    "FROM dis_kaynak_kayitlari "
                    "WHERE kaynak = 'osm' AND kaynakta_var_mi "
                    "AND (normalize_veri->>'il_id')::int = :il_id "
                    "AND coalesce(normalize_veri->>'ad', '') <> '' "
                    "AND NOT (normalize_veri->>'cemevi')::boolean "
                    "AND normalize_veri->>'ilce_id' IS NOT NULL"
                ),
                {"il_id": il_id},
            )
        )

    def adres_adaylari(self, il_id: int) -> list[Any]:
        """2C'ye açık konumlar: koordinatı yok ya da önceki 2C sonucu (geokod veya adres
        aşamasında OSM eşleşmesi) olan, yayınlanmamış cami listesi konumları.

        2B'nin (mahalle + ad) bulduğu eşleşmelere, kullanıcı/yönetici koordinatlarına ve
        kilitli konumlara dokunulmaz.
        """
        return list(
            self._oturum.execute(
                text(
                    "SELECT k.id AS konum_id, k.ad, k.adres, k.mahalle, i.ad AS ilce_adi "
                    "FROM konumlar k "
                    "JOIN ilceler i ON i.id = k.ilce_id "
                    "JOIN dis_kaynak_kayitlari dk "
                    "  ON dk.konum_id = k.id AND dk.kaynak = 'cami_listesi' "
                    "WHERE k.il_id = :il_id AND k.durum = 'aktif' "
                    "AND k.koordinat_durumu <> 'dogrulandi' "
                    "AND NOT ('geom' = ANY(k.kilitli_alanlar)) "
                    "AND (k.koordinat_yontemi IS NULL "
                    "  OR k.koordinat_yontemi = 'geokod' "
                    "  OR (k.koordinat_yontemi = 'osm_eslesme' AND EXISTS ("
                    "    SELECT 1 FROM dis_kaynak_kayitlari o WHERE o.kaynak = 'osm' "
                    "    AND o.konum_id = k.id "
                    "    AND o.normalize_veri->'eslesme'->>'asama' = 'adres')))"
                ),
                {"il_id": il_id},
            )
        )

    def yakin_osm_camileri(
        self, il_id: int, enlem: float, boylam: float, yaricap_m: float
    ) -> list[Any]:
        """Noktaya yarıçap içindeki, henüz bir konuma bağlanmamış OSM camileri (metre)."""
        return list(
            self._oturum.execute(
                text(
                    "WITH n AS (SELECT ST_SetSRID(ST_MakePoint(:boylam, :enlem), 4326)::geography"
                    " AS p), "
                    "o AS (SELECT dis_kimlik, normalize_veri->>'ad' AS ad, "
                    "  (normalize_veri->>'enlem')::float AS enlem, "
                    "  (normalize_veri->>'boylam')::float AS boylam "
                    "  FROM dis_kaynak_kayitlari "
                    "  WHERE kaynak = 'osm' AND kaynakta_var_mi AND konum_id IS NULL "
                    "  AND (normalize_veri->>'il_id')::int = :il_id "
                    "  AND coalesce(normalize_veri->>'ad', '') <> '' "
                    "  AND NOT (normalize_veri->>'cemevi')::boolean) "
                    "SELECT o.dis_kimlik, o.ad, o.enlem, o.boylam, "
                    "  ST_Distance(n.p, "
                    "    ST_SetSRID(ST_MakePoint(o.boylam, o.enlem), 4326)::geography)"
                    "  AS mesafe_m "
                    "FROM o, n "
                    "WHERE ST_DWithin(n.p, ST_SetSRID(ST_MakePoint(o.boylam, o.enlem), 4326)"
                    "  ::geography, :yaricap)"
                ),
                {"il_id": il_id, "enlem": enlem, "boylam": boylam, "yaricap": yaricap_m},
            )
        )

    def nokta_konumu(self, il_id: int, enlem: float, boylam: float) -> NoktaKonumu:
        satir = self._oturum.execute(
            text(
                "WITH n AS (SELECT ST_SetSRID(ST_MakePoint(:boylam, :enlem), 4326) AS p) "
                "SELECT "
                "(SELECT i.id FROM ilceler i, n WHERE i.il_id = :il_id AND i.sinir IS NOT NULL "
                " AND ST_Contains(i.sinir, n.p) LIMIT 1) AS ilce_id, "
                "m.id AS mahalle_id, m.ad AS mahalle_adi "
                "FROM n LEFT JOIN mahalleler m ON m.il_id = :il_id AND ST_Contains(m.sinir, n.p)"
                " LIMIT 1"
            ),
            {"il_id": il_id, "enlem": enlem, "boylam": boylam},
        ).one()
        return NoktaKonumu(satir.ilce_id, satir.mahalle_id, satir.mahalle_adi)
