import asyncio

import pytest

from kitap import ag, bulut, bulut_ayar
from kitap.depo import Depo, KayitHatasi
from kitap.model import Kitap


class SahteSupabase:
    """Üyelik ve satır güvenliğini taklit eden küçük sunucu."""

    def __init__(self):
        self.uyeler, self.jetonlar, self.satirlar, self.kapali = {}, {}, {}, False
        self.kodlar = {}

    def _oturum(self, eposta):
        n = len(self.jetonlar)
        self.jetonlar[f"e{n}"] = self.jetonlar[f"y{n}"] = eposta
        u = self.uyeler[eposta]
        return 200, {"access_token": f"e{n}", "refresh_token": f"y{n}", "expires_in": 3600,
                     "user": {"id": u["id"], "email": eposta, "user_metadata": {"ad": u["ad"]}}}

    async def istek(self, yontem, url, govde=None, basliklar=None):
        if self.kapali:
            raise ag.AgHatasi("kapalı")
        assert basliklar["apikey"] == "sb_publishable_x"
        yol = url.removeprefix("https://ornek.supabase.co")
        if yol == "/auth/v1/signup":
            if govde["email"] in self.uyeler:
                return 422, {"error_code": "user_already_exists"}
            self.uyeler[govde["email"]] = {"id": f"u{len(self.uyeler)}", "sifre": govde["password"], **govde["data"]}
            return self._oturum(govde["email"])
        if yol.endswith("grant_type=password"):
            u = self.uyeler.get(govde["email"])
            if not u or u["sifre"] != govde["password"]:
                return 400, {"error_code": "invalid_credentials"}
            return self._oturum(govde["email"])
        if yol.endswith("grant_type=refresh_token"):
            e = self.jetonlar.pop(govde["refresh_token"], None)
            return self._oturum(e) if e else (400, {"error_code": "refresh_token_not_found"})
        if yol == "/auth/v1/recover":
            if govde["email"] in self.uyeler:
                self.kodlar[govde["email"]] = "482910"
            return 200, {}
        if yol == "/auth/v1/verify":
            if self.kodlar.pop(govde["email"], None) != govde["token"] or govde["type"] != "recovery":
                return 403, {"error_code": "otp_expired"}
            return self._oturum(govde["email"])
        e = self.jetonlar.get(basliklar.get("Authorization", "").removeprefix("Bearer "))
        if not e:
            return 401, {}
        kimlik = self.uyeler[e]["id"]
        if yol == "/auth/v1/user" and yontem == "PUT":
            if govde.get("password") == self.uyeler[e]["sifre"]:
                return 422, {"error_code": "same_password"}
            self.uyeler[e].update(govde.get("data", {}), sifre=govde.get("password", self.uyeler[e]["sifre"]))
            return 200, {"id": kimlik}
        if yol.startswith("/rest/v1/kitaplik") and yontem == "GET":
            return 200, [{"veri": self.satirlar[kimlik]}] if kimlik in self.satirlar else []
        if yol.startswith("/rest/v1/kitaplik"):
            if govde["kullanici_id"] != kimlik:
                return 403, {"code": "42501"}
            self.satirlar[kimlik] = govde["veri"]
            return 201, None
        if yol.endswith("hesabimi_sil"):
            del self.uyeler[e]
            self.satirlar.pop(kimlik, None)
            return 204, None
        return 204, None


@pytest.fixture
def sunucu(monkeypatch):
    s = SahteSupabase()
    monkeypatch.setattr(ag, "istek", s.istek)
    monkeypatch.setattr(bulut_ayar, "URL", "https://ornek.supabase.co")
    monkeypatch.setattr(bulut_ayar, "ANAHTAR", "sb_publishable_x")
    return s


def kitap(depo, u, ad):
    return next((k for k in depo.kitaplar(u) if k.baslik == ad), None)


async def esitle(depo, u, b):
    gelen = await b.cek()
    if gelen:
        depo.birlestir(u, gelen)
    await b.yaz(depo.disari(u))


def test_silinen_uygulamadan_sonra_liste_geri_gelir(sunucu, tmp_path):
    async def calis():
        b = bulut.Bulut()
        await b.uye_ol("Begüm", "b@ornek.com", "uzunsifre")
        d = Depo(tmp_path / "telefon.db")
        u = d.bulut_hesabi(b.kimlik, b.ad, b.eposta)
        d.puan_ver(u, kitap(d, u, "Dune").id, 5)
        kid, _ = d.kitap_ekle(u, Kitap("Özel Kitap", "Yazar", etiketler=["a", "b"]))
        d.okuma_yap(u, kid, "okuyorum")
        await esitle(d, u, b)

        yeni = Depo(tmp_path / "yeni.db")
        b2 = bulut.Bulut()
        await b2.giris_yap("b@ornek.com", "uzunsifre")
        v = yeni.bulut_hesabi(b2.kimlik, b2.ad, b2.eposta)
        await esitle(yeni, v, b2)
        assert kitap(yeni, v, "Dune").puan == 5
        oz = kitap(yeni, v, "Özel Kitap")
        assert (oz.okuma, oz.etiketler) == ("okuyorum", ["a", "b"])

        # Silinen kitap diğer cihazda da silinir, geri dirilmez.
        yeni.kitap_sil(v, oz.id)
        await esitle(yeni, v, b2)
        await esitle(d, u, b)
        await esitle(yeni, v, b2)
        assert kitap(d, u, "Özel Kitap") is None and kitap(yeni, v, "Özel Kitap") is None
    asyncio.run(calis())


def test_iki_cihazda_yeni_olan_kazanir(tmp_path):
    a, b = Depo(tmp_path / "a.db"), Depo(tmp_path / "b.db")
    ua, ub = a.bulut_hesabi("x", "X", "x@x"), b.bulut_hesabi("x", "X", "x@x")
    a.puan_ver(ua, kitap(a, ua, "Dune").id, 2)
    b.puan_ver(ub, kitap(b, ub, "Dune").id, 5)
    b.favori_yap(ub, kitap(b, ub, "1984").id, True)
    a.puan_ver(ua, kitap(a, ua, "Vakıf").id, 4)
    assert a.birlestir(ua, b.disari(ub))
    b.birlestir(ub, a.disari(ua))
    for d, u in ((a, ua), (b, ub)):
        assert kitap(d, u, "Dune").puan == 5 and kitap(d, u, "1984").favori and kitap(d, u, "Vakıf").puan == 4
    assert not a.birlestir(ua, b.disari(ub))


def test_hatalar_ve_oturum_yenileme(sunucu):
    async def calis():
        jetonlar = []
        b = bulut.Bulut(jeton_degisti=jetonlar.append)
        await b.uye_ol("A", "a@ornek.com", "uzunsifre")
        with pytest.raises(KayitHatasi, match="zaten"):
            await bulut.Bulut().uye_ol("A", "a@ornek.com", "uzunsifre")
        with pytest.raises(KayitHatasi, match="yanlış"):
            await bulut.Bulut().giris_yap("a@ornek.com", "baska")
        c = bulut.Bulut(jetonlar[-1])
        assert await c.cek() is None and c.ad == "A"
        with pytest.raises(bulut.OturumBitti):
            await bulut.Bulut(jetonlar[-1]).cek()  # anahtar bir kez kullanılır
        sunucu.kapali = True
        with pytest.raises(bulut.BaglantiHatasi):
            await c.cek()
        sunucu.kapali = False
        await c.hesap_sil()
        with pytest.raises(KayitHatasi):
            await bulut.Bulut().giris_yap("a@ornek.com", "uzunsifre")
    asyncio.run(calis())


def test_depoda_gizli_anahtar_yok(monkeypatch):
    assert bulut_ayar.ANAHTAR == "" or bulut_ayar.ANAHTAR.startswith("sb_publishable_")
    monkeypatch.setattr(bulut_ayar, "URL", "https://ornek.supabase.co")
    monkeypatch.setattr(bulut_ayar, "ANAHTAR", "sb_secret_x")
    assert not bulut.acik()


def test_sifre_sifirlama_ve_hesap_guncelleme(sunucu):
    async def calis():
        await bulut.Bulut().uye_ol("A", "a@ornek.com", "eskisifre1")
        b = bulut.Bulut()
        await b.sifre_kodu_iste("yok@ornek.com")  # hesabın olmadığını belli etmez
        await b.sifre_kodu_iste("a@ornek.com")
        with pytest.raises(KayitHatasi, match="Kod yanlış"):
            await b.kodla_gir("a@ornek.com", "000000")
        await b.sifre_kodu_iste("a@ornek.com")
        await b.kodla_gir("a@ornek.com", "482910")
        with pytest.raises(KayitHatasi, match="farklı"):
            await b.sifre_degistir("eskisifre1")
        await b.sifre_degistir("yenisifre1")
        await b.ad_degistir("Begüm")
        c = bulut.Bulut()
        with pytest.raises(KayitHatasi):
            await c.giris_yap("a@ornek.com", "eskisifre1")
        await c.giris_yap("a@ornek.com", "yenisifre1")
        assert c.ad == "Begüm"
    asyncio.run(calis())


def test_yeni_alanlar_esitlenir_ve_eski_surumle_uyumlu(tmp_path):
    a, b = Depo(tmp_path / "a.db"), Depo(tmp_path / "b.db")
    ua, ub = a.bulut_hesabi("x", "X", "x@x"), b.bulut_hesabi("x", "X", "x@x")
    kid, _ = a.kitap_ekle(ua, Kitap("Taslak", "Yazar"))
    b.birlestir(ub, a.disari(ua))
    a.kitap_duzenle(ua, kid, Kitap("Taslak", "Yazar", sayfa=321, etiketler=["deniz"]))
    a.okuma_yap(ua, kid, "okudum")
    a.not_yaz(ua, kid, " çok güzel ")
    a.hedef_kaydet(ua, 12)
    b.birlestir(ub, a.disari(ua))
    k = kitap(b, ub, "Taslak")
    assert (k.sayfa, k.etiketler, k.notlar, b.kullanici(ub)["hedef"]) == (321, ["deniz"], "çok güzel", 12)
    assert k.bitis and k.bitis == kitap(a, ua, "Taslak").bitis
    # Önceki sürümün yazdığı belgede yeni alanlar yoktur.
    eski = a.disari(ua)
    del eski["hedef"]
    for x in eski["durum"].values():
        x.pop("notlar"), x.pop("bitis")
    c = Depo(tmp_path / "c.db")
    uc = c.bulut_hesabi("x", "X", "x@x")
    assert c.birlestir(uc, eski) and kitap(c, uc, "Taslak").okuma == "okudum"


def test_katalog_kitabi_duzenlenemez(tmp_path):
    d = Depo(tmp_path / "d.db")
    u = d.bulut_hesabi("x", "X", "x@x")
    d.kitap_duzenle(u, kitap(d, u, "Dune").id, Kitap("Bozuk", "Bozuk"))
    assert kitap(d, u, "Dune") and not kitap(d, u, "Bozuk")
