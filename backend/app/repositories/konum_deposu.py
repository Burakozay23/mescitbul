"""Herkese açık konum sorguları (PostGIS).

Görünürlük kuralı tek yerde uygulanır: tüm sorgular `_ACIK_KONUMLAR` alt sorgusundan okur,
o da `HERKESE_ACIK_KOSUL`u kullanır. Bu dosyada `konumlar` tablosu başka hiçbir yerde
doğrudan okunmaz; böylece bir sorguda görünürlük kontrolünü unutmak mümkün olmaz.

Sorgulara f-string ile yalnızca bu dosyadaki SABİT parçalar eklenir; kullanıcıdan gelen
tüm değerler parametre olarak gönderilir (aşağıdaki S608 uyarıları bu yüzden yanlış alarmdır).
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Row, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Session
from sqlalchemy.types import Text

from app.models.konum import HERKESE_ACIK_KOSUL

_ACIK_KONUMLAR = f"(SELECT * FROM konumlar WHERE {HERKESE_ACIK_KOSUL})"  # noqa: S608

_OZET_SUTUNLARI = """
    k.id, k.ad, k.ibadet_yeri_turu, tt.anahtar AS tesis_turu, k.bina_adi,
    i.ad AS ilce, k.mahalle,
    (k.dogrulama_durumu = 'dogrulandi' AND k.koordinat_durumu = 'dogrulandi') AS dogrulandi_mi,
    ST_Y(k.geom::geometry) AS enlem, ST_X(k.geom::geometry) AS boylam,
    COALESCE((
        SELECT array_agg(o.anahtar ORDER BY o.siralama, o.anahtar)
        FROM konum_ozellik_degerleri d
        JOIN ozellik_tanimlari o ON o.id = d.ozellik_tanimi_id
        WHERE d.konum_id = k.id AND d.deger = 'true'::jsonb AND o.aktif_mi
    ), '{}') AS ozellikler
"""

_KAYNAK = f"""
    FROM {_ACIK_KONUMLAR} k
    JOIN tesis_turleri tt ON tt.id = k.tesis_turu_id
    JOIN ilceler i ON i.id = k.ilce_id
"""


@dataclass(frozen=True)
class KonumSuzgeci:
    """Harita ve arama uç noktalarında ortak süzgeçler (hepsi isteğe bağlı)."""

    ibadet_yeri_turu: str | None = None
    tesis_turu: str | None = None
    ozellikler: tuple[str, ...] = field(default_factory=tuple)

    def sql(self) -> tuple[str, dict[str, Any]]:
        parcalar: list[str] = []
        degerler: dict[str, Any] = {}
        if self.ibadet_yeri_turu:
            parcalar.append("k.ibadet_yeri_turu = :suz_tur")
            degerler["suz_tur"] = self.ibadet_yeri_turu
        if self.tesis_turu:
            parcalar.append("tt.anahtar = :suz_tesis")
            degerler["suz_tesis"] = self.tesis_turu
        for sira, anahtar in enumerate(self.ozellikler):
            parcalar.append(
                "EXISTS (SELECT 1 FROM konum_ozellik_degerleri d "  # noqa: S608
                "JOIN ozellik_tanimlari o ON o.id = d.ozellik_tanimi_id "
                f"WHERE d.konum_id = k.id AND o.anahtar = :suz_oz{sira} "
                "AND d.deger = 'true'::jsonb)"
            )
            degerler[f"suz_oz{sira}"] = anahtar
        return "".join(f" AND {p}" for p in parcalar), degerler


class KonumDeposu:
    def __init__(self, oturum: Session) -> None:
        self._oturum = oturum

    def yakin(
        self, enlem: float, boylam: float, yaricap_m: float, adet: int, suzgec: KonumSuzgeci
    ) -> Sequence[Row[Any]]:
        """Yarıçap içindekiler, yakından uzağa. `adet` kadar satır döner."""
        ek, degerler = suzgec.sql()
        sorgu = text(
            "WITH n AS (SELECT ST_SetSRID(ST_MakePoint(:boylam, :enlem), 4326)::geography AS p) "
            f"SELECT {_OZET_SUTUNLARI}, ST_Distance(k.geom, n.p) AS mesafe_m "
            f"{_KAYNAK} CROSS JOIN n "
            f"WHERE ST_DWithin(k.geom, n.p, :yaricap){ek} "
            "ORDER BY mesafe_m, k.id LIMIT :adet"
        )
        return self._oturum.execute(
            sorgu,
            {"enlem": enlem, "boylam": boylam, "yaricap": yaricap_m, "adet": adet, **degerler},
        ).all()

    def alan(
        self, bati: float, guney: float, dogu: float, kuzey: float, adet: int, suzgec: KonumSuzgeci
    ) -> Sequence[Row[Any]]:
        """Dikdörtgenin içindekiler (kenar üzerindekiler dahil), merkeze yakından uzağa."""
        ek, degerler = suzgec.sql()
        sorgu = text(
            "WITH z AS (SELECT ST_MakeEnvelope(:bati, :guney, :dogu, :kuzey, 4326) AS e) "
            f"SELECT {_OZET_SUTUNLARI} "
            f"{_KAYNAK} CROSS JOIN z "
            f"WHERE ST_Covers(z.e, k.geom::geometry){ek} "
            "ORDER BY ST_Distance(k.geom::geometry, ST_Centroid(z.e)), k.id LIMIT :adet"
        )
        return self._oturum.execute(
            sorgu,
            {"bati": bati, "guney": guney, "dogu": dogu, "kuzey": kuzey, "adet": adet, **degerler},
        ).all()

    def ara(
        self,
        sorgu_metni: str,
        desenler: list[str],
        benzerlik_esigi: float,
        adet: int,
        suzgec: KonumSuzgeci,
    ) -> Sequence[Row[Any]]:
        """Ad, bina, mahalle, adres ve ilçe adında arama.

        Sıra: tüm kelimeler adında geçenler, sonra adres/ilçe dahil hepsini içerenler, sonra
        yazım hatasıyla benzeyenler (trigram kelime benzerliği). Aynı gruptakiler ada
        benzerliğe göre sıralanır. `sorgu_metni` ve `desenler` normalleştirilmiş
        (tr_normalize) gelmelidir.
        """
        ek, degerler = suzgec.sql()
        metin = "(k.arama_metni || ' ' || tr_normalize(i.ad))"
        sorgu = text(
            f"SELECT {_OZET_SUTUNLARI}, "
            "(tr_normalize(k.ad) LIKE ALL(:desenler)) AS adda, "
            f"({metin} LIKE ALL(:desenler)) AS tam, "
            "similarity(:q, tr_normalize(k.ad)) AS ad_puani, "
            f"word_similarity(:q, {metin}) AS puan "
            f"{_KAYNAK} "
            f"WHERE ({metin} LIKE ALL(:desenler) OR word_similarity(:q, {metin}) >= :esik){ek} "
            "ORDER BY adda DESC, tam DESC, ad_puani DESC, puan DESC, k.ad, k.id LIMIT :adet"
        ).bindparams(bindparam("desenler", type_=ARRAY(Text)))
        return self._oturum.execute(
            sorgu,
            {
                "q": sorgu_metni,
                "desenler": desenler,
                "esik": benzerlik_esigi,
                "adet": adet,
                **degerler,
            },
        ).all()

    def detay(self, konum_id: uuid.UUID) -> Row[Any] | None:
        sorgu = text(
            f"SELECT {_OZET_SUTUNLARI}, k.adres, k.kat, k.tarif, k.aciklama, "
            "il.ad AS il, k.guncellenme_zamani "
            f"{_KAYNAK} JOIN iller il ON il.id = k.il_id "
            "WHERE k.id = :id"
        )
        return self._oturum.execute(sorgu, {"id": konum_id}).one_or_none()

    def ozellik_degerleri(self, konum_id: uuid.UUID) -> Sequence[Row[Any]]:
        """Konumun tüm (etkin) özellik değerleri; konum herkese açık değilse boş döner."""
        sorgu = text(
            "SELECT o.anahtar, o.etiket, o.veri_tipi, d.deger, d.dogrulandi_mi "  # noqa: S608
            f"FROM {_ACIK_KONUMLAR} k "
            "JOIN konum_ozellik_degerleri d ON d.konum_id = k.id "
            "JOIN ozellik_tanimlari o ON o.id = d.ozellik_tanimi_id "
            "WHERE k.id = :id AND o.aktif_mi ORDER BY o.siralama, o.anahtar"
        )
        return self._oturum.execute(sorgu, {"id": konum_id}).all()
