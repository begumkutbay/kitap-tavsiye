from datetime import date, timedelta

from kitap.depo import Depo
from kitap.gunluk import Kayit, kalan_gun, ozetli_yillar, seri, tarih_yaz, yil_ozeti
from kitap.model import Kitap

BUGUN = date(2026, 12, 27)


def gun(n):
    return (BUGUN - timedelta(n)).isoformat()


def test_seri():
    assert seri([], BUGUN) == 0
    assert seri([Kayit(1, gun(0), 5), Kayit(2, gun(0), 5), Kayit(1, gun(1), 5), Kayit(1, gun(3), 5)], BUGUN) == 2
    assert seri([Kayit(1, gun(1), 5), Kayit(1, gun(2), 5)], BUGUN) == 2  # bugün daha bitmedi
    assert seri([Kayit(1, gun(2), 5)], BUGUN) == 0


def test_kalan_gun():
    k = Kitap("A", "B", sayfa=200, id=1, ilerleme=50)
    kayit = [Kayit(1, gun(1), 30), Kayit(1, gun(0), 10), Kayit(2, gun(0), 500)]
    assert kalan_gun(k, kayit, BUGUN) == 5
    assert kalan_gun(k, kayit[:1], BUGUN) is None and kalan_gun(Kitap("A", "B", id=1), kayit, BUGUN) is None


def test_yil_ozeti():
    def k(ad, bitis, tur, sayfa=None, puan=None):
        return Kitap(ad, "Y", tur, sayfa=sayfa, bitis=bitis, okuma="okudum", puan=puan)
    liste = [k("a", "2026-03-01", "Roman", 100, 5), k("b", "2026-01-31", "Roman", None, 3), k("c", "2025-05-05", "Tarih"),
             k("d", None, "Tarih"), Kitap("e", "Y", bitis="2026-02-02", okuma="okuyorum")]
    o = yil_ozeti(liste, [Kayit(1, "2026-01-01", 5), Kayit(2, "2026-01-01", 5), Kayit(1, "2025-01-01", 5)], 2026)
    assert [x.baslik for x in o.kitaplar] == ["b", "a"] and (o.sayfa, o.sayfasi_bilinen) == (100, 1)
    assert o.aylar[:3] == [1, 0, 1] and o.tur == "Roman" and [x.baslik for x in o.en_iyiler] == ["a"]
    assert o.okunan_gun == 1 and ozetli_yillar(liste, BUGUN) == [2025, 2026]
    assert yil_ozeti([liste[0], k("f", "2026-04-04", "Tarih")], [], 2026).tur == ""  # berabere
    assert tarih_yaz("2026-12-07") == "7 Aralık 2026"


def test_gunluk_ilerletir_ve_duzeltilir(depo, kullanici):
    kid, _ = depo.kitap_ekle(kullanici, Kitap("Uzun", "Y", sayfa=333))
    for n in (3, 2, 1):
        depo.gunluk_yaz(kullanici, kid, BUGUN - timedelta(n), 7)
    assert depo.kitap(kullanici, kid).okunan_sayfa == 21  # yuvarlama birikmez
    depo.gunluk_yaz(kullanici, kid, BUGUN - timedelta(1), 10)
    assert depo.kitap(kullanici, kid).okunan_sayfa == 24
    depo.gunluk_yaz(kullanici, kid, BUGUN - timedelta(1), 0)
    assert depo.kitap(kullanici, kid).okunan_sayfa == 14 and len(depo.gunluk(kullanici)) == 2
    depo.gunluk_yaz(kullanici, kid, BUGUN, 900)
    assert depo.kitap(kullanici, kid).ilerleme == 100


def test_ozet_alinti_ve_gunluk_esitlenir(tmp_path):
    a, b = Depo(tmp_path / "a.db"), Depo(tmp_path / "b.db")
    ua, ub = a.bulut_hesabi("x", "X", "x@x"), b.bulut_hesabi("x", "X", "x@x")
    kid = next(k.id for k in a.kitaplar(ua) if k.baslik == "Dune")
    a.ozet_yaz(ua, kid, " Çöl gezegeni ")
    a.alintilari_yaz(ua, kid, [{"metin": "“Korku”", "sayfa": 8}, {"metin": " ", "sayfa": None}])
    a.sayfa_sayisi_yaz(ua, kid, 700)
    a.gunluk_yaz(ua, kid, BUGUN, 20)
    assert b.birlestir(ub, a.disari(ua)) and not b.birlestir(ub, a.disari(ua))
    k = next(k for k in b.kitaplar(ub) if k.baslik == "Dune")
    assert (k.sayfa, k.okunan_sayfa) == (700, 20)
    assert (k.ozetim, k.alintilar) == ("Çöl gezegeni", [{"metin": "“Korku”", "sayfa": 8}])
    assert [(x.tarih, x.sayfa) for x in b.gunluk(ub)] == [(BUGUN.isoformat(), 20)]
    # Silinen günlük kaydı diğer cihazda da silinir.
    b.gunluk_yaz(ub, k.id, BUGUN, 0)
    a.birlestir(ua, b.disari(ub))
    assert a.gunluk(ua) == []
    # Hâlâ eski sürümü açık olan bir cihaz puan değiştirirse özet ve alıntı kaybolmaz.
    eski = a.disari(ua)
    del eski["gunluk"]
    d = eski["durum"]["katalog/dune|frank herbert"]
    del d["ozetim"], d["alintilar"]
    d.update(puan=4, z=d["z"] + 10)
    assert a.birlestir(ua, eski)
    k = a.kitap(ua, kid)
    assert k.puan == 4 and k.ozetim and k.alintilar


def test_bitis_tarihi(depo, kullanici):
    kid = depo.kitaplar(kullanici)[0].id
    depo.okuma_yap(kullanici, kid, "okudum")
    depo.bitis_yaz(kullanici, kid, date(2020, 5, 1))
    assert depo.kitap(kullanici, kid).bitis == "2020-05-01"
    depo.bitis_yaz(kullanici, kid, None)
    assert depo.kitap(kullanici, kid).bitis is None
