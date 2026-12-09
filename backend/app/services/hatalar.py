"""Servis katmanının iş kuralı hataları.

Servis HTTP bilmez: yalnızca makine için bir `kod` ve kullanıcıya gösterilecek Türkçe
`detay` verir. Hangi koda hangi HTTP durumunun karşılık geldiğine API katmanı karar verir
(`app/api/hatalar.py`).
"""


class ServisHatasi(Exception):
    def __init__(self, kod: str, detay: str) -> None:
        super().__init__(detay)
        self.kod = kod
        self.detay = detay
