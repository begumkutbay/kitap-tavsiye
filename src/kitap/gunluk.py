"""Okuma günlüğü ve yıl özeti hesapları. Ekrandan ve veritabanından bağımsızdır."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil

from .model import Kitap

AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")


@dataclass(frozen=True)
class Kayit:
    kitap_id: int
    tarih: str  # YYYY-AA-GG
    sayfa: int


def tarih_yaz(tarih: str) -> str:
    t = date.fromisoformat(tarih)
    return f"{t.day} {AYLAR[t.month - 1]} {t.year}"


def gunluk_toplam(kayitlar: list[Kayit]) -> Counter:
    toplam = Counter()
    for k in kayitlar:
        toplam[k.tarih] += k.sayfa
    return toplam


def seri(kayitlar: list[Kayit], bugun: date) -> int:
    """Üst üste okunan gün sayısı. Bugün henüz okunmadıysa dünden sayar."""
    gunler = {k.tarih for k in kayitlar}
    gun = bugun if bugun.isoformat() in gunler else bugun - timedelta(1)
    n = 0
    while gun.isoformat() in gunler:
        n, gun = n + 1, gun - timedelta(1)
    return n


def kalan_gun(k: Kitap, kayitlar: list[Kayit], bugun: date) -> int | None:
    """Son iki haftanın hızıyla kitabın kaç günde biteceği; yeterli kayıt yoksa None."""
    bas = (bugun - timedelta(13)).isoformat()
    kitabin = [x for x in kayitlar if x.kitap_id == k.id and bas <= x.tarih <= bugun.isoformat()]
    if not k.sayfa or len(kitabin) < 2:
        return None
    gecen = (bugun - date.fromisoformat(min(x.tarih for x in kitabin))).days + 1
    hiz = sum(x.sayfa for x in kitabin) / gecen
    return ceil(k.sayfa * (1 - k.ilerleme / 100) / hiz)


@dataclass(frozen=True)
class YilOzeti:
    yil: int
    kitaplar: list[Kitap]      # bitirme sırasıyla
    sayfa: int
    sayfasi_bilinen: int       # `sayfa` kaç kitabın toplamı
    aylar: list[int]           # her ay biten kitap sayısı
    tur: str                   # en çok okunan tür; eşitlik varsa boş
    en_iyiler: list[Kitap]     # 4 ve 5 puanlılar, en çok üç
    okunan_gun: int            # günlükte kaydı olan gün


def yil_ozeti(kitaplar: list[Kitap], kayitlar: list[Kayit], yil: int) -> YilOzeti:
    on = f"{yil}-"
    biten = sorted((k for k in kitaplar if k.okuma == "okudum" and (k.bitis or "").startswith(on)),
                   key=lambda k: k.bitis)
    sayfalar = [k.sayfa for k in biten if k.sayfa]
    aylar = [0] * 12
    for k in biten:
        aylar[int(k.bitis[5:7]) - 1] += 1
    turler = Counter(k.kategori for k in biten).most_common(2)
    tek = turler and (len(turler) == 1 or turler[0][1] > turler[1][1])
    return YilOzeti(
        yil, biten, sum(sayfalar), len(sayfalar), aylar, turler[0][0] if tek else "",
        sorted((k for k in biten if (k.puan or 0) >= 4), key=lambda k: -k.puan)[:3],
        len({x.tarih for x in kayitlar if x.tarih.startswith(on)}))


def ozetli_yillar(kitaplar: list[Kitap], bugun: date) -> list[int]:
    return sorted({int(k.bitis[:4]) for k in kitaplar if k.okuma == "okudum" and k.bitis} | {bugun.year})
