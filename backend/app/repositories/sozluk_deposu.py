"""Bölge (il/ilçe) araması, sözlük tabloları ve sağlık kontrolü sorguları."""

from collections.abc import Sequence
from typing import Any

from sqlalchemy import Row, select, text
from sqlalchemy.orm import Session

from app.models import OzellikTanimi, TesisTuru


class SozlukDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def tesis_turleri(self) -> Sequence[TesisTuru]:
        return self._oturum.scalars(
            select(TesisTuru).where(TesisTuru.aktif_mi).order_by(TesisTuru.siralama)
        ).all()

    def ozellik_tanimlari(self) -> Sequence[OzellikTanimi]:
        return self._oturum.scalars(
            select(OzellikTanimi)
            .where(OzellikTanimi.aktif_mi)
            .order_by(OzellikTanimi.siralama, OzellikTanimi.anahtar)
        ).all()

    def bolge_ara(self, sorgu_metni: str, adet: int) -> Sequence[Row[Any]]:
        """İl ve ilçe adlarında (alternatif adlar dahil) kelime başı araması.

        `sorgu_metni` normalleştirilmiş (tr_normalize) gelmelidir. Sınır kutusu, ilçe için
        kendi sınırından, il için ilçelerinin sınırlarından hesaplanır; sınır yoksa boş döner.
        """
        sorgu = text(
            """
            WITH aday AS (
                SELECT 'ilce' AS tur, i.id::text AS kimlik, i.ad, il.ad AS il,
                       i.sinir::box2d AS kutu,
                       (SELECT bool_or(tr_normalize(x) = :q)
                        FROM unnest(array_prepend(i.ad, i.alternatif_adlar)) x) AS tam
                FROM ilceler i JOIN iller il ON il.id = i.il_id
                WHERE EXISTS (
                    SELECT 1 FROM unnest(array_prepend(i.ad, i.alternatif_adlar)) x
                    WHERE tr_normalize(x) LIKE :bas OR tr_normalize(x) LIKE :kelime_bas
                )
                UNION ALL
                SELECT 'il', il.id::text, il.ad, NULL,
                       COALESCE(il.sinir::box2d,
                                (SELECT ST_Extent(x.sinir) FROM ilceler x WHERE x.il_id = il.id)),
                       tr_normalize(il.ad) = :q
                FROM iller il
                WHERE tr_normalize(il.ad) LIKE :bas OR tr_normalize(il.ad) LIKE :kelime_bas
            )
            SELECT tur, kimlik, ad, il,
                   ST_XMin(kutu) AS bati, ST_YMin(kutu) AS guney,
                   ST_XMax(kutu) AS dogu, ST_YMax(kutu) AS kuzey
            FROM aday
            ORDER BY tam DESC, (tur = 'il') DESC, ad
            LIMIT :adet
            """
        )
        desen = sorgu_metni.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return self._oturum.execute(
            sorgu,
            {"q": sorgu_metni, "bas": f"{desen}%", "kelime_bas": f"% {desen}%", "adet": adet},
        ).all()

    def postgis_surumu(self) -> str:
        return str(self._oturum.execute(text("SELECT postgis_lib_version()")).scalar_one())
