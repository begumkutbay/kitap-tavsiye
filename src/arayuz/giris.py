import flet as ft

from kitap import bulut
from kitap.depo import KayitHatasi
from kitap.oneri import baslangic_secimi

from .kapak import kapak
from .parcalar import baslik, soluk
from .uyelik import uyelik_formu


def giris_ekrani(uyg) -> ft.Control:
    """Kapak panosu ve yanında (telefonda altında) form."""
    form = uyelik_formu(uyg) if bulut.acik() else _cihaz_formu(uyg)
    kitaplar = baslangic_secimi(uyg.depo.kitaplar(0), 15)
    if uyg.genis:
        return ft.Row([_duvar(kitaplar, 5, 118), form], spacing=56, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                      alignment=ft.MainAxisAlignment.CENTER)
    return ft.Column([_duvar(kitaplar[:4] if bulut.acik() else kitaplar[:8], 4, 78), form], spacing=0,
                     horizontal_alignment=ft.CrossAxisAlignment.CENTER)


def _cihaz_formu(uyg) -> ft.Control:
    """Bulut ayarlı değilken: hesap yalnızca bu cihazda."""
    uye_ol = False
    ad = ft.TextField(label="Kullanıcı adı", autofocus=True)
    sifre = ft.TextField(label="Şifre", password=True, can_reveal_password=True)
    tekrar = ft.TextField(label="Şifre (tekrar)", password=True, can_reveal_password=True, visible=False)
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)
    ana = ft.FilledButton("Giriş yap", height=48)
    gecis = ft.TextButton("Hesabın yok mu? Üye ol")
    not_ = soluk("Hesabın ve listelerin yalnızca bu cihazda saklanır. Şifreni unutursan "
                 "sıfırlanamaz.", 13, visible=False)

    def hata_goster(metin: str):
        hata.value, hata.visible = metin, bool(metin)
        uyg.page.update()

    def gonder(e):
        try:
            if uyg.tek_kisilik:
                kimlik = uyg.depo.sifresiz_ac(ad.value)
            elif uye_ol:
                if sifre.value != tekrar.value:
                    return hata_goster("Şifreler birbiriyle aynı değil.")
                kimlik = uyg.depo.kayit_ol(ad.value, sifre.value)
            else:
                kimlik = uyg.depo.giris_yap(ad.value, sifre.value)
        except KayitHatasi as h:
            return hata_goster(str(h))
        uyg.oturum_ac(kimlik)

    def degistir(e):
        nonlocal uye_ol
        uye_ol = not uye_ol
        tekrar.visible = not_.visible = uye_ol
        ana.content = "Üye ol" if uye_ol else "Giriş yap"
        gecis.content = "Zaten hesabın var mı? Giriş yap" if uye_ol else "Hesabın yok mu? Üye ol"
        hata_goster("")

    ana.on_click = gonder
    gecis.on_click = degistir
    for alan in (ad, sifre, tekrar):
        alan.on_submit = gonder

    if uyg.tek_kisilik:
        ad.label, ana.content = "Adın", "Başla"
        sifre.visible = gecis.visible = False
        not_.value, not_.visible = "Kitapların ve puanların yalnızca bu telefonda, tarayıcıda saklanır.", True

    return ft.Container(
        padding=24,
        content=ft.Column(
            [baslik("Kitap Tavsiye", 34),
             soluk("Okuduklarını puanla, sana uyan kitapları bul.", 16),
             ft.Container(height=12), ad, sifre, tekrar, not_, hata, ana, gecis],
            width=380, tight=True, spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )


def _duvar(kitaplar, sutun: int, en: int) -> ft.Control:
    """Kapaklardan, sütunları kademeli duran bir pano."""
    return ft.Row([
        ft.Container(
            ft.Column([kapak(k, en, golge=True) for k in kitaplar[i::sutun]], spacing=14, tight=True),
            margin=ft.Margin.only(top=0 if i % 2 else en * 0.35))
        for i in range(sutun)
    ], spacing=14, tight=True, vertical_alignment=ft.CrossAxisAlignment.START)
