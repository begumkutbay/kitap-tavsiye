"""Kitaplıkta arama, filtreleme ve sıralama."""

from dataclasses import dataclass

from .metin import sadelestir
from .model import Kitap

SIRALAMALAR = {
    "varsayilan": "Varsayılan",
    "baslik": "Ada göre (A-Z)",
    "yazar": "Yazara göre (A-Z)",
    "yeni": "Yeniden eskiye",
    "eski": "Eskiden yeniye",
    "puan": "Puanıma göre",
}
SAYFA_ARALIKLARI = {
    "hepsi": ("Hepsi", 0, None),
    "kisa": ("200 sayfaya kadar", 0, 200),
    "orta": ("201-400 sayfa", 201, 400),
    "uzun": ("401-600 sayfa", 401, 600),
    "cok_uzun": ("600 sayfadan uzun", 601, None),
}


@dataclass
class Filtre:
    metin: str = ""
    kategori: str | None = None
    min_yil: int | None = None
    max_yil: int | None = None
    sayfa: str = "hepsi"
    min_puan: int = 0
    siralama: str = "varsayilan"

    @property
    def ek_filtre_sayisi(self) -> int:
        return sum([self.min_yil is not None, self.max_yil is not None,
                    self.sayfa != "hepsi", self.min_puan > 0])


def _turkce_sira(metin: str):
    alfabe = "abcçdefgğhıijklmnoöprsştuüvyz"
    kucuk = metin.replace("I", "ı").replace("İ", "i").lower()
    return [alfabe.index(h) + 100 if h in alfabe else min(ord(h), 99) for h in kucuk]


def uygula(kitaplar: list[Kitap], f: Filtre) -> list[Kitap]:
    kelimeler = sadelestir(f.metin).split()
    _, alt, ust = SAYFA_ARALIKLARI[f.sayfa]

    def uyar(k: Kitap) -> bool:
        if kelimeler:
            hedef = sadelestir(" ".join([k.baslik, k.yazar, k.kategori, *k.etiketler]))
            if not all(s in hedef for s in kelimeler):
                return False
        if f.kategori and k.kategori != f.kategori:
            return False
        # Bilgisi olmayan kitap, o bilgiye göre filtrelenince listelenmez.
        if f.min_yil is not None and (k.yil is None or k.yil < f.min_yil):
            return False
        if f.max_yil is not None and (k.yil is None or k.yil > f.max_yil):
            return False
        if f.sayfa != "hepsi" and (
            k.sayfa is None or k.sayfa < alt or (ust is not None and k.sayfa > ust)
        ):
            return False
        return (k.puan or 0) >= f.min_puan

    sonuc = [k for k in kitaplar if uyar(k)]
    if f.siralama == "baslik":
        sonuc.sort(key=lambda k: _turkce_sira(k.baslik))
    elif f.siralama == "yazar":
        sonuc.sort(key=lambda k: _turkce_sira(k.yazar))
    elif f.siralama == "yeni":
        sonuc.sort(key=lambda k: (k.yil is None, -(k.yil or 0)))
    elif f.siralama == "eski":
        sonuc.sort(key=lambda k: (k.yil is None, k.yil or 0))
    elif f.siralama == "puan":
        sonuc.sort(key=lambda k: -(k.puan or 0))
    return sonuc
