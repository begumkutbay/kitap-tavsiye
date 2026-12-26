"""Şifremi unuttum: e-postaya gelen kodla yeni şifre belirleme."""

import asyncio

import flet as ft

from kitap.bulut import Bulut
from kitap.depo import KayitHatasi

from .parcalar import baslik, eposta_gecerli, soluk

BEKLEME = 60  # Supabase aynı adrese dakikada bir e-posta gönderir


def sifirlama_formu(uyg, ilk_eposta: str, yerel: int | None, don) -> ft.Control:
    bulut = Bulut()
    kod_asamasi = dogrulandi = False
    adres = ""

    ust, alt = baslik("Şifreni sıfırla", 30), soluk("", 15)
    eposta = ft.TextField(label="E-posta", value=ilk_eposta, prefix_icon=ft.Icons.MAIL_OUTLINE, autocorrect=False,
                          keyboard_type=ft.KeyboardType.EMAIL, autofill_hints=ft.AutofillHint.EMAIL)
    kod = ft.TextField(label="E-postana gelen kod", prefix_icon=ft.Icons.PIN_OUTLINED, max_length=10, counter="",
                       keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter(),
                       autofill_hints=ft.AutofillHint.ONE_TIME_CODE)
    sifre = ft.TextField(label="Yeni şifre", helper="En az 8 karakter", prefix_icon=ft.Icons.LOCK_OUTLINE,
                         password=True, can_reveal_password=True, autofill_hints=ft.AutofillHint.NEW_PASSWORD)
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)
    halka = ft.ProgressRing(width=20, height=20, stroke_width=2.5, visible=False)
    yazi = ft.Text("", size=16, font_family="MetinKalin")
    dugme = ft.FilledButton(content=ft.Row([halka, yazi], alignment=ft.MainAxisAlignment.CENTER, tight=True), height=52)
    yeniden = ft.TextButton("Kodu yeniden gönder")
    geri = ft.TextButton("Girişe dön", icon=ft.Icons.ARROW_BACK, on_click=lambda e: don(eposta.value))

    def ciz():
        alt.value = (f"{adres} ile açılmış bir hesap varsa kod birazdan gelir. Gelen kutunda yoksa "
                     "istenmeyen (spam) klasörüne bak." if kod_asamasi
                     else "Hesabının e-postasını yaz, sana tek kullanımlık bir kod gönderelim.")
        eposta.visible = not kod_asamasi
        kod.visible = kod_asamasi and not dogrulandi
        yeniden.visible = kod_asamasi and not dogrulandi
        sifre.visible = kod_asamasi
        yazi.value = "Şifremi değiştir" if kod_asamasi else "Kod gönder"

    def goster(metin: str = "", bekle: bool = False):
        hata.value, hata.visible = metin, bool(metin)
        halka.visible = dugme.disabled = geri.disabled = bekle
        uyg.page.update()

    async def geri_say():
        yeniden.disabled = True
        for kalan in range(BEKLEME, 0, -1):
            if uyg.kimlik or not yeniden.visible:
                return
            yeniden.content = f"Kodu yeniden gönder ({kalan})"
            uyg.page.update()
            await asyncio.sleep(1)
        yeniden.content, yeniden.disabled = "Kodu yeniden gönder", False
        uyg.page.update()

    async def kod_iste(e=None):
        nonlocal kod_asamasi, adres
        if dugme.disabled:
            return
        if not eposta_gecerli(eposta.value):
            return goster("Geçerli bir e-posta adresi yaz.")
        goster(bekle=True)
        try:
            adres = eposta.value.strip()
            await bulut.sifre_kodu_iste(adres)
        except KayitHatasi as h:
            return goster(str(h))
        kod_asamasi, kod.value = True, ""
        ciz()
        goster()
        uyg.page.run_task(geri_say)

    async def degistir(e=None):
        nonlocal dogrulandi
        if dugme.disabled:
            return
        if not dogrulandi and len(kod.value) < 6:
            return goster("E-postana gelen kodun tamamını yaz.")
        if len(sifre.value) < 8:
            return goster("Yeni şifre en az 8 karakter olmalı.")
        goster(bekle=True)
        try:
            if not dogrulandi:
                await bulut.kodla_gir(adres, kod.value)
                dogrulandi = True  # kod bir kez geçer; şifre reddedilirse yeniden sorulmaz
                ciz()
            await bulut.sifre_degistir(sifre.value)
            await uyg.bulutla_ac(bulut, yerel)
        except KayitHatasi as h:
            return goster(str(h))
        uyg.bildir("Şifren değişti. Listelerin yerinde.")

    async def ana(e):
        await (degistir() if kod_asamasi else kod_iste())

    dugme.on_click = eposta.on_submit = sifre.on_submit = ana
    yeniden.on_click = kod_iste
    ciz()
    return ft.AutofillGroup(ft.Column(
        [ust, alt, ft.Container(height=6), eposta, kod, sifre, hata, dugme, yeniden, geri],
        tight=True, spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
