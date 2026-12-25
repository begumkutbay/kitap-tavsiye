import asyncio

import httpx
import pytest

from kitap import internet, oneri
from kitap.depo import Depo, KayitHatasi
from kitap.filtre import Filtre, uygula
from kitap.metin import sadelestir
from kitap.model import Kitap


def bul(depo, kullanici, baslik):
    return next(k for k in depo.kitaplar(kullanici) if k.baslik == baslik)


def test_sadelestir():
    assert sadelestir("  ŞEKER  Portakalı ") == "seker portakali"
    assert sadelestir("İSTANBUL") == sadelestir("istanbul") == sadelestir("ISTANBUL")


def test_hesap(depo, kullanici):
    assert depo.giris_yap("DENEME", "gizli123") == kullanici
    for ad, sifre in [("Deneme", "yanlis1"), ("yok", "gizli123")]:
        with pytest.raises(KayitHatasi):
            depo.giris_yap(ad, sifre)
    for ad, sifre in [("deneme", "baska123"), ("ab", "gizli123"), ("Ayşe", "123")]:
        with pytest.raises(KayitHatasi):
            depo.kayit_ol(ad, sifre)


def test_sifre_duz_saklanmaz_ve_tuzlanir(depo, tmp_path):
    depo.kayit_ol("Birinci", "aynisifre")
    depo.kayit_ol("İkinci", "aynisifre")
    ozetler = [s["ozet"] for s in depo._db.execute("SELECT ozet FROM kullanici")]
    assert len(set(ozetler)) == 2
    assert b"aynisifre" not in (tmp_path / "test.db").read_bytes()


def test_kayitlar_kalici_ve_katalog_cogalmaz(depo, kullanici, tmp_path):
    k = bul(depo, kullanici, "Dune")
    depo.favori_yap(kullanici, k.id, True)
    depo.puan_ver(kullanici, k.id, 5)
    depo.okuma_yap(kullanici, k.id, "okudum")
    adet = len(depo.kitaplar(kullanici))
    ikinci = Depo(tmp_path / "test.db")
    y = bul(ikinci, kullanici, "Dune")
    assert (y.favori, y.puan, y.okuma) == (True, 5, "okudum")
    assert len(ikinci.kitaplar(kullanici)) == adet
    ikinci.kapat()


def test_kullanici_kitaplari_birbirinden_ayri(depo, kullanici):
    diger = depo.kayit_ol("Diğer", "gizli123")
    kid, yeni = depo.kitap_ekle(kullanici, Kitap("Benim Kitabım", "Ben"))
    assert yeni
    assert depo.kitap_ekle(kullanici, Kitap("BENİM KİTABIM", "ben")) == (kid, False)
    assert depo.kitap(diger, kid) is None
    depo.kitap_sil(diger, kid)
    assert depo.kitap(kullanici, kid)
    depo.puan_ver(kullanici, kid, 4)
    depo.kitap_sil(kullanici, kid)
    assert depo.kitap(kullanici, kid) is None


def test_katalog_silinemez(depo, kullanici):
    k = bul(depo, kullanici, "Dune")
    depo.kitap_sil(kullanici, k.id)
    depo.kitap_sil(0, k.id)
    assert bul(depo, kullanici, "Dune")


def test_oneri(depo, kullanici):
    assert oneri.oner(depo.kitaplar(kullanici)) == []
    depo.puan_ver(kullanici, bul(depo, kullanici, "Suç ve Ceza").id, 5)
    s = oneri.oner(depo.kitaplar(kullanici))
    assert {o.kitap.baslik for o in s[:2]} == {"Karamazov Kardeşler", "Yeraltından Notlar"}
    assert "aynı yazardan" in s[0].neden
    assert "Suç ve Ceza" not in [o.kitap.baslik for o in s]
    assert s == oneri.oner(depo.kitaplar(kullanici))


def test_dusuk_puan_oneriyi_azaltir(depo, kullanici):
    depo.puan_ver(kullanici, bul(depo, kullanici, "Dune").id, 5)
    depo.puan_ver(kullanici, bul(depo, kullanici, "1984").id, 1)
    sira = [o.kitap.baslik for o in oneri.oner(depo.kitaplar(kullanici), 50)]
    assert "Vakıf" in sira and "Cesur Yeni Dünya" not in sira


def test_baslangic_secimi_cesitli(depo, kullanici):
    secim = oneri.baslangic_secimi(depo.kitaplar(kullanici), 8)
    assert len({k.kategori for k in secim}) == 8


def test_filtre(depo, kullanici):
    hepsi = depo.kitaplar(kullanici)
    assert [k.baslik for k in uygula(hepsi, Filtre(metin="seker"))] == ["Şeker Portakalı"]
    assert {k.kategori for k in uygula(hepsi, Filtre(kategori="Tarih"))} == {"Tarih"}
    s = uygula(hepsi, Filtre(min_yil=1900, max_yil=1950, siralama="eski"))
    assert s and all(1900 <= k.yil <= 1950 for k in s) and s[0].yil <= s[-1].yil
    k = [Kitap("a", "x", sayfa=200), Kitap("b", "x", sayfa=201), Kitap("c", "x")]
    assert [i.baslik for i in uygula(k, Filtre(sayfa="kisa"))] == ["a"]
    adlar = [Kitap(b, "x") for b in ("Zil", "Şal", "Çam", "Cam", "İp", "Işık")]
    assert [i.baslik for i in uygula(adlar, Filtre(siralama="baslik"))] == [
        "Cam", "Çam", "Işık", "İp", "Şal", "Zil"]


def _ara(cevap):
    async def calis():
        async with httpx.AsyncClient(transport=httpx.MockTransport(cevap)) as c:
            return await internet.ara("deneme", istemci=c)
    return asyncio.run(calis())


def test_internet_eksik_bilgiyi_uydurmaz():
    def cevap(istek):
        if "google" in istek.url.host:
            return httpx.Response(200, json={"items": [{"id": "g1", "volumeInfo": {"title": "Kitap"}}]})
        return httpx.Response(200, json={"docs": [
            {"key": "/w/1", "title": "KİTAP"},
            {"key": "/w/2", "title": "Diğer", "author_name": ["A"], "cover_i": 7}]})
    s = _ara(cevap)
    assert [k.baslik for k in s] == ["Kitap", "Diğer"]
    assert (s[0].yil, s[0].sayfa, s[0].puan) == (None, None, None)
    assert s[1].kapak.endswith("/7-M.jpg")


def test_internet_bir_servis_cokerse():
    def cevap(istek):
        if "google" in istek.url.host:
            return httpx.Response(429)
        return httpx.Response(200, json={"docs": [{"key": "1", "title": "Var"}]})
    assert [k.baslik for k in _ara(cevap)] == ["Var"]
    with pytest.raises(internet.AramaHatasi):
        _ara(lambda i: httpx.Response(500))


def test_ilerleme_ve_eski_veritabani(tmp_path):
    import sqlite3

    yol = tmp_path / "eski.db"
    d = Depo(yol)
    u = d.kayit_ol("Eski", "gizli123")
    k = bul(d, u, "Dune")
    d.favori_yap(u, k.id, True)
    d.kapat()
    ham = sqlite3.connect(yol)
    ham.execute("ALTER TABLE durum DROP COLUMN ilerleme")
    ham.execute("ALTER TABLE kitap DROP COLUMN kapak_arandi")
    ham.commit()
    ham.close()
    d = Depo(yol)
    d.ilerleme_yaz(u, k.id, 140)
    y = bul(d, u, "Dune")
    assert y.favori and y.ilerleme == 100
    d.kapat()


def test_benzerler(depo, kullanici):
    s = oneri.benzerler(bul(depo, kullanici, "Vakıf"), depo.kitaplar(kullanici))
    assert s[0].baslik == "Ben, Robot"
    assert "Vakıf" not in [k.baslik for k in s]


def test_kapak_yalnizca_dogru_kitaptan_alinir():
    def cevap(istek):
        if "google" in istek.url.host:
            return httpx.Response(200, json={})
        return httpx.Response(200, json={"docs": [
            {"title": "Dune Messiah", "author_name": ["Frank Herbert"], "cover_i": 1},
            {"title": "Dune", "author_name": ["Başka Biri"], "cover_i": 2},
            {"title": "Dune", "author_name": ["Frank Herbert"], "cover_i": 3}]})

    async def calis(k):
        async with httpx.AsyncClient(transport=httpx.MockTransport(cevap)) as c:
            return await internet.kapak_bul(k, c)
    assert asyncio.run(calis(Kitap("Dune", "Frank Herbert"))).endswith("/3-M.jpg")
    assert asyncio.run(calis(Kitap("Vakıf", "Isaac Asimov"))) == ""


def test_tema_kaydi(depo, kullanici):
    assert depo.kullanici(kullanici)["tema"] == "gece"
    depo.tema_kaydet(kullanici, "bal", False)
    k = depo.kullanici(kullanici)
    assert (k["tema"], k["koyu_tema"]) == ("bal", 0)


def test_tarayici_deposu_yeniden_acilinca_korunur():
    from kitap import tarayici

    class Tercih(dict):
        async def get(self, a):
            return dict.get(self, a)

        async def set(self, a, d):
            self[a] = d

    async def calis():
        t = Tercih()
        d = await tarayici.ac(t)
        gorev = asyncio.create_task(tarayici.izle(d, t, 0.01))
        u = d.sifresiz_ac("Begüm")
        d.oturum_kaydet(u)
        d.puan_ver(u, bul(d, u, "Dune").id, 5)
        await asyncio.sleep(0.05)
        gorev.cancel()
        y = await tarayici.ac(t)
        assert y.oturum() == u and bul(y, u, "Dune").puan == 5
        with pytest.raises(KayitHatasi):
            y.giris_yap("Begüm", "")
    asyncio.run(calis())
