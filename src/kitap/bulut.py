"""Supabase ile üyelik ve liste eşitleme."""

import time

from . import ag, bulut_ayar
from .depo import KayitHatasi

MESAJLAR = {
    "invalid_credentials": "E-posta veya şifre yanlış.",
    "user_already_exists": "Bu e-postayla zaten bir hesap var. Giriş yapmayı dene.",
    "email_exists": "Bu e-postayla zaten bir hesap var. Giriş yapmayı dene.",
    "weak_password": "Bu şifre çok zayıf, daha uzun bir şifre seç.",
    "email_address_invalid": "Bu e-posta adresi geçerli görünmüyor.",
    "validation_failed": "E-posta adresini kontrol et.",
    "email_not_confirmed": "Önce e-postana gelen bağlantıyla hesabını doğrula.",
    "signup_disabled": "Yeni üyelik şu an kapalı.",
    "otp_expired": "Kod yanlış ya da süresi dolmuş. Yeni bir kod iste.",
    "same_password": "Yeni şifren eskisinden farklı olmalı.",
    "reauthentication_needed": "Güvenlik için çıkış yapıp yeniden giriş yap, sonra dene.",
    "email_address_not_authorized": "Şifre e-postası henüz gönderilemiyor. Uygulamanın sahibine haber ver.",
    "over_request_rate_limit": "Çok fazla deneme yapıldı. Birkaç dakika sonra yeniden dene.",
    "over_email_send_rate_limit": "Çok fazla deneme yapıldı. Bir süre sonra yeniden dene.",
}


class OturumBitti(Exception):
    """Yenileme anahtarı artık geçersiz; kullanıcı yeniden giriş yapmalı."""


class BaglantiHatasi(KayitHatasi):
    pass


def acik() -> bool:
    # Yanlışlıkla yazılmış gizli anahtarla asla bağlanma.
    return bool(bulut_ayar.URL) and bulut_ayar.ANAHTAR.startswith("sb_publishable_")


def _hata(durum: int, yanit) -> KayitHatasi:
    kod = (yanit.get("error_code") or yanit.get("code")) if isinstance(yanit, dict) else None
    if durum >= 500:
        return BaglantiHatasi("Üyelik sunucusu şu an yanıt vermiyor. Biraz sonra yeniden dene.")
    return KayitHatasi(MESAJLAR.get(kod) or f"İşlem tamamlanamadı ({kod or durum}).")


class Bulut:
    """Tek bir kullanıcının oturumu. `jeton_degisti`, yeni yenileme anahtarını saklar."""

    def __init__(self, yenileme: str = "", jeton_degisti=lambda jeton: None):
        self.yenileme, self.jeton_degisti = yenileme, jeton_degisti
        self.erisim, self.bitis = "", 0.0
        self.kimlik = self.eposta = self.ad = ""

    async def _istek(self, yontem: str, yol: str, govde=None, yetkili=False, **ek):
        basliklar = {"apikey": bulut_ayar.ANAHTAR, "Content-Type": "application/json", **ek}
        if yetkili:
            if time.time() > self.bitis - 60:
                await self._yenile()
            basliklar["Authorization"] = f"Bearer {self.erisim}"
        try:
            return await ag.istek(yontem, bulut_ayar.URL.rstrip("/") + yol, govde, basliklar)
        except ag.AgHatasi:
            raise BaglantiHatasi("Sunucuya ulaşılamadı. İnternetin çalışıyorsa biraz sonra yeniden dene.") from None

    def _oturum(self, y: dict):
        self.erisim, self.bitis = y["access_token"], time.time() + y.get("expires_in", 3600)
        self.yenileme = y["refresh_token"]
        k = y["user"]
        self.kimlik, self.eposta = k["id"], k.get("email", "")
        self.ad = (k.get("user_metadata") or {}).get("ad") or self.eposta.split("@")[0]
        self.jeton_degisti(self.yenileme)

    async def _yenile(self):
        durum, y = await self._istek(
            "POST", "/auth/v1/token?grant_type=refresh_token", {"refresh_token": self.yenileme})
        if durum in (400, 401, 403):
            raise OturumBitti
        if durum != 200:
            raise _hata(durum, y)
        self._oturum(y)

    async def uye_ol(self, ad: str, eposta: str, sifre: str):
        durum, y = await self._istek(
            "POST", "/auth/v1/signup", {"email": eposta, "password": sifre, "data": {"ad": ad}})
        if durum not in (200, 201):
            raise _hata(durum, y)
        if "access_token" not in y:
            raise KayitHatasi("Hesabın açıldı. E-postana gelen bağlantıyla doğrulayıp giriş yap.")
        self._oturum(y)

    async def giris_yap(self, eposta: str, sifre: str):
        durum, y = await self._istek(
            "POST", "/auth/v1/token?grant_type=password", {"email": eposta, "password": sifre})
        if durum != 200:
            raise _hata(durum, y)
        self._oturum(y)

    async def sifre_kodu_iste(self, eposta: str):
        """Hesap varsa e-postaya tek kullanımlık kod gönderir. Hesabın olup olmadığını söylemez."""
        durum, y = await self._istek("POST", "/auth/v1/recover", {"email": eposta})
        if durum >= 500:
            raise KayitHatasi("Kod e-postası gönderilemedi. Biraz sonra yeniden dene.")
        if durum != 200:
            raise _hata(durum, y)

    async def kodla_gir(self, eposta: str, kod: str):
        durum, y = await self._istek(
            "POST", "/auth/v1/verify", {"type": "recovery", "email": eposta, "token": kod})
        if durum != 200:
            raise _hata(durum, y)
        self._oturum(y)

    async def _hesap_guncelle(self, govde: dict):
        durum, y = await self._istek("PUT", "/auth/v1/user", govde, yetkili=True)
        if durum != 200:
            raise _hata(durum, y)

    async def sifre_degistir(self, sifre: str):
        await self._hesap_guncelle({"password": sifre})

    async def ad_degistir(self, ad: str):
        await self._hesap_guncelle({"data": {"ad": ad}})
        self.ad = ad

    async def cek(self) -> dict | None:
        durum, y = await self._istek("GET", "/rest/v1/kitaplik?select=veri", yetkili=True)
        if durum != 200:
            raise _hata(durum, y)
        return y[0]["veri"] if y else None

    async def yaz(self, veri: dict):
        durum, y = await self._istek(
            "POST", "/rest/v1/kitaplik?on_conflict=kullanici_id",
            {"kullanici_id": self.kimlik, "veri": veri}, yetkili=True,
            Prefer="resolution=merge-duplicates,return=minimal")
        if durum not in (200, 201, 204):
            raise _hata(durum, y)

    async def hesap_sil(self):
        durum, y = await self._istek("POST", "/rest/v1/rpc/hesabimi_sil", {}, yetkili=True)
        if durum not in (200, 204):
            raise _hata(durum, y)

    async def cikis(self):
        await self._istek("POST", "/auth/v1/logout?scope=local", {}, yetkili=True)
