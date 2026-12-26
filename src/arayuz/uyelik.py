"""E-posta ve şifreyle üyelik ekranı (Supabase ayarlıysa kullanılır)."""

import flet as ft

from kitap.bulut import Bulut
from kitap.depo import KayitHatasi

from .parcalar import baslik, eposta_gecerli, soluk
from .sifirlama import sifirlama_formu


def uyelik_formu(uyg) -> ft.Control:
    uye_ol = uyg.ilk_acilis
    yerel = uyg.yerel_hesap  # bu cihazda üyelikten önce tutulmuş liste

    ad = ft.TextField(label="Adın", prefix_icon=ft.Icons.PERSON_OUTLINE, autofill_hints=ft.AutofillHint.NAME)
    eposta = ft.TextField(label="E-posta", prefix_icon=ft.Icons.MAIL_OUTLINE, autocorrect=False,
                          keyboard_type=ft.KeyboardType.EMAIL, autofill_hints=ft.AutofillHint.EMAIL)
    sifre = ft.TextField(label="Şifre", prefix_icon=ft.Icons.LOCK_OUTLINE, password=True, can_reveal_password=True)
    tasi = ft.Checkbox(label="Bu cihazdaki listemi hesabıma ekle", value=True, visible=bool(yerel))
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)
    halka = ft.ProgressRing(width=20, height=20, stroke_width=2.5, visible=False)
    yazi = ft.Text("", size=16, font_family="MetinKalin")
    dugme = ft.FilledButton(content=ft.Row([halka, yazi], alignment=ft.MainAxisAlignment.CENTER, tight=True), height=52)
    ust, alt = baslik("", 30), soluk("", 15)
    gizlilik = soluk("E-postan ve listelerin hesabında saklanır, başkaları göremez. İstediğin an "
                     "Hesap sayfasından silebilirsin.", 13)
    unuttum = ft.TextButton("Şifremi unuttum")
    gecis_soru, gecis = soluk("", 15), ft.TextButton("")

    def ciz():
        ust.value = "Hesabını oluştur" if uye_ol else "Tekrar hoş geldin"
        alt.value = ("Listelerin her cihazında seninle olsun." if uye_ol
                     else "Listelerin kaldığın yerde duruyor.")
        yazi.value = "Üye ol" if uye_ol else "Giriş yap"
        ad.visible = gizlilik.visible = uye_ol
        unuttum.visible = not uye_ol
        sifre.helper = "En az 8 karakter" if uye_ol else None
        sifre.autofill_hints = ft.AutofillHint.NEW_PASSWORD if uye_ol else ft.AutofillHint.PASSWORD
        gecis_soru.value = "Zaten hesabın var mı?" if uye_ol else "Hesabın yok mu?"
        gecis.content = "Giriş yap" if uye_ol else "Üye ol"

    def goster(metin: str = "", bekle: bool = False):
        hata.value, hata.visible = metin, bool(metin)
        halka.visible = dugme.disabled = gecis.disabled = unuttum.disabled = bekle
        uyg.page.update()

    async def gonder(e):
        if dugme.disabled:
            return
        if uye_ol and not ad.value.strip():
            return goster("Adını yaz.")
        if not eposta_gecerli(eposta.value):
            return goster("Geçerli bir e-posta adresi yaz.")
        if len(sifre.value) < (8 if uye_ol else 1):
            return goster("Şifre en az 8 karakter olmalı." if uye_ol else "Şifreni yaz.")
        goster(bekle=True)
        bulut = Bulut()
        try:
            if uye_ol:
                await bulut.uye_ol(ad.value.strip(), eposta.value.strip(), sifre.value)
            else:
                await bulut.giris_yap(eposta.value.strip(), sifre.value)
            await uyg.bulutla_ac(bulut, yerel if tasi.value else None)
        except KayitHatasi as h:
            goster(str(h))

    def degistir(e):
        nonlocal uye_ol
        uye_ol = not uye_ol
        ciz()
        goster()

    def girise_don(adres: str):
        eposta.value, sifre.value = adres, ""
        kutu.content = form
        goster()

    def sifirla(e):
        kutu.content = sifirlama_formu(uyg, eposta.value, yerel if tasi.value else None, girise_don)
        uyg.page.update()

    dugme.on_click, gecis.on_click, unuttum.on_click = gonder, degistir, sifirla
    for alan in (ad, eposta, sifre):
        alan.on_submit = gonder
    ciz()
    form = ft.AutofillGroup(ft.Column(
            [ust, alt, ft.Container(height=6), ad, eposta, sifre, tasi, hata, dugme, unuttum, gizlilik,
             ft.Row([gecis_soru, gecis], alignment=ft.MainAxisAlignment.CENTER, spacing=2)],
            tight=True, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
    kutu = ft.Container(form, width=420, padding=24)
    return kutu
