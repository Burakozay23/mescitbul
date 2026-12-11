"""Uygulama ayarları.

Tüm yapılandırma ortam değişkenlerinden (veya .env dosyasından) okunur.
Kodda sabit adres, şifre veya anahtar bulunmaz.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

GELISTIRME_JWT_ANAHTARI = "yalnizca_gelistirme_icin_degistirin"


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    ortam: Literal["gelistirme", "test", "uretim"] = "gelistirme"

    veritabani_url: str = Field(
        # localhost değil 127.0.0.1: Windows localhost'u önce IPv6'ya (::1) çevirir; Docker
        # portu yalnızca IPv4'te açtığı için bağlantı yanıtsız kalıp uzun süre takılır.
        default="postgresql+psycopg://mescitbul:gelistirme_sifresi_degistirin@127.0.0.1:5432/mescitbul",
    )

    jwt_gizli_anahtar: str = GELISTIRME_JWT_ANAHTARI

    # Google ile giriş: kimlik belgesinin `aud` alanında beklenen OAuth istemci kimlikleri
    # (virgülle ayrılmış; mobilde "Web" istemcisinin kimliği). Gizli değildir ama ortama göre
    # değişir. Boşsa Google ile giriş kapalıdır (503).
    google_istemci_kimlikleri: str = ""

    # Kendi kartlarımız: erişim kartı kısa ömürlü; yenileme kartı her kullanımda yenilenir ve
    # süresi baştan başlar. Kullanıcı bu süre boyunca uygulamayı hiç açmazsa yeniden giriş
    # gerekir (mobil bunu Google ile sessizce yapar).
    erisim_karti_suresi_dk: int = Field(default=15, gt=0, le=60)
    yenileme_karti_suresi_gun: int = Field(default=90, gt=0, le=365)

    cors_izinli_kaynaklar: str = "http://localhost:5173"

    # GPS doğrulama parametreleri — kodda değil, burada ayarlanır
    gps_esik_m: int = Field(default=100, gt=0, le=1000)
    gps_maks_dogruluk_m: int = Field(default=50, gt=0, le=500)
    gps_maks_yas_sn: int = Field(default=120, gt=0, le=3600)

    # Cami listesi kaynağı. Değerler yalnızca yerel .env dosyasında tutulur;
    # uygulama çalışırken kullanılmaz, yalnızca scripts/import_cami_listesi.py okur.
    cami_listesi_url: str | None = None
    cami_listesi_pano_kimligi: str | None = None
    cami_listesi_il_filtre_alani: str | None = None
    cami_listesi_ilce_filtre_alani: str | None = None

    # İstasyon listesi kaynağının adresi (yalnızca scripts/import_istasyon_listesi.py okur).
    istasyon_listesi_url: str | None = None

    # Kendi barındırdığımız Nominatim (docker compose --profile geokod). Yalnızca içe aktarma
    # betikleri kullanır.
    nominatim_url: str = "http://127.0.0.1:8088"

    @property
    def cors_kaynak_listesi(self) -> list[str]:
        return [k.strip() for k in self.cors_izinli_kaynaklar.split(",") if k.strip()]

    @property
    def google_istemci_kimlik_listesi(self) -> list[str]:
        return [k.strip() for k in self.google_istemci_kimlikleri.split(",") if k.strip()]

    @model_validator(mode="after")
    def _uretim_guvenligi(self) -> "Ayarlar":
        """Üretimde zayıf veya örnek JWT anahtarıyla başlamayı engeller."""
        if self.ortam == "uretim":
            if (
                self.jwt_gizli_anahtar == GELISTIRME_JWT_ANAHTARI
                or len(self.jwt_gizli_anahtar) < 32
            ):
                raise ValueError(
                    "Üretim ortamında JWT_GIZLI_ANAHTAR en az 32 karakterlik "
                    "rastgele bir değer olmalı."
                )
            if any(k.startswith("http://localhost") for k in self.cors_kaynak_listesi):
                raise ValueError("Üretim ortamında CORS listesinde localhost bulunamaz.")
        return self


@lru_cache
def ayarlari_getir() -> Ayarlar:
    return Ayarlar()
