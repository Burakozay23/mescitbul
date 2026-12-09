"""Coğrafi yardımcılar (veritabanından bağımsız)."""

import math

DUNYA_YARICAPI_M = 6_371_000.0


def mesafe_m(enlem1: float, boylam1: float, enlem2: float, boylam2: float) -> float:
    """İki nokta arası yaklaşık mesafe (haversine, metre)."""
    f1, f2 = math.radians(enlem1), math.radians(enlem2)
    df = f2 - f1
    dl = math.radians(boylam2 - boylam1)
    a = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * DUNYA_YARICAPI_M * math.asin(math.sqrt(a))
