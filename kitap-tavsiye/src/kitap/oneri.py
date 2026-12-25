"""Kişiye özel öneri motoru.

Kullanıcının puanlarından, favorilerinden ve okuma listesinden bir zevk profili
çıkarır; her aday kitabı yazar, kategori ve konu etiketlerine göre puanlar.
Rastgelelik yoktur: aynı kayıtlar aynı öneriyi verir.
"""

from collections import defaultdict
from dataclasses import dataclass
from math import log

from .metin import sadelestir
from .model import Kitap

AGIRLIK = {"yazar": 3.0, "kategori": 1.0, "etiket": 1.5}


@dataclass
class Oneri:
    kitap: Kitap
    skor: float
    neden: str
    kaynak: Kitap


def _begeni(k: Kitap) -> float:
    """Bir kitabın profile katkısı. Düşük puan eksi yazar."""
    if k.puan is not None:
        temel = {1: -2.0, 2: -1.0, 3: 0.25, 4: 1.5, 5: 2.5}[k.puan]
    else:
        temel = {"okudum": 0.5, "okuyorum": 0.75, "okuyacagim": 0.5}.get(k.okuma, 0.0)
    return temel + (1.5 if k.favori else 0.0)


def _ozellikler(k: Kitap) -> set[tuple[str, str]]:
    ozellik = {("yazar", sadelestir(y)) for y in k.yazar.split(",") if y.strip()}
    if k.kategori != "Genel":
        ozellik.add(("kategori", sadelestir(k.kategori)))
    return ozellik | {("etiket", sadelestir(e)) for e in k.etiketler}


def oner(kitaplar: list[Kitap], adet: int = 10) -> list[Oneri]:
    kaynaklar = [(k, _begeni(k)) for k in kitaplar if _begeni(k)]
    if not any(b > 0 for _, b in kaynaklar):
        return []

    # Çok kitapta geçen özellik (ör. "klasik") daha az ayırt edicidir.
    sayi: dict = defaultdict(int)
    for k in kitaplar:
        for o in _ozellikler(k):
            sayi[o] += 1
    deger = {o: AGIRLIK[o[0]] * (1 + log(len(kitaplar) / n)) for o, n in sayi.items()}

    sonuc = []
    for aday in kitaplar:
        if aday.okuma or aday.favori or aday.puan is not None:
            continue
        aday_oz = _ozellikler(aday)
        skor, en_iyi, en_katki = 0.0, None, 0.0
        for kaynak, begeni in kaynaklar:
            katki = begeni * sum(deger[o] for o in aday_oz & _ozellikler(kaynak))
            skor += katki
            if katki > en_katki:
                en_iyi, en_katki = kaynak, katki
        if skor > 0 and en_iyi:
            sonuc.append(Oneri(aday, skor, _neden(aday, en_iyi), en_iyi))
    sonuc.sort(key=lambda o: (-o.skor, o.kitap.baslik))
    return sonuc[:adet]


def _neden(aday: Kitap, kaynak: Kitap) -> str:
    ortak = _ozellikler(aday) & _ozellikler(kaynak)
    if any(tur == "yazar" for tur, _ in ortak):
        return f"“{kaynak.baslik}” ile aynı yazardan"
    konular = [e for e in aday.etiketler if ("etiket", sadelestir(e)) in ortak]
    if konular:
        return f"“{kaynak.baslik}” gibi: {', '.join(konular[:2])}"
    return f"“{kaynak.baslik}” ile aynı türde: {aday.kategori}"


def benzerler(kitap: Kitap, kitaplar: list[Kitap], adet: int = 8) -> list[Kitap]:
    """Yazarı, konusu ya da kategorisi ortak kitaplar; en yakını başta."""
    oz = _ozellikler(kitap)
    puanli = [(sum(AGIRLIK[o[0]] for o in oz & _ozellikler(k)), k) for k in kitaplar if k.id != kitap.id]
    return [k for p, k in sorted(puanli, key=lambda x: (-x[0], x[1].baslik)) if p > 1][:adet]


def baslangic_secimi(kitaplar: list[Kitap], adet: int = 12) -> list[Kitap]:
    """Yeni kullanıcı için her kategoriden sırayla birer kitap."""
    gruplar: dict[str, list[Kitap]] = {}
    for k in kitaplar:
        if k.sahip == 0:
            gruplar.setdefault(k.kategori, []).append(k)
    sira = max((len(g) for g in gruplar.values()), default=0)
    return [g[i] for i in range(sira) for g in gruplar.values() if i < len(g)][:adet]
