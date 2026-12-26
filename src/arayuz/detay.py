import asyncio

import flet as ft

from kitap import oneri
from kitap.internet import magaza_baglantilari
from kitap.model import OKUMA_DURUMLARI

from .ekranlar import kitap_penceresi
from .kapak import kapak, palet
from .parcalar import baslik, raf, soluk


def _ilerleme_metni(k, yuzde: int) -> str:
    if k.sayfa:
        return f"{k.sayfa * yuzde // 100}. sayfadasın (%{yuzde})"
    return f"%{yuzde} okundu"


def detay_gorunumu(uyg, kitap_id: int) -> ft.View:
    arka = ft.Container(height=300, left=0, right=0, top=0)
    govde = ft.Column(spacing=24, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    yazilan = None  # henüz kaydedilmemiş not

    def not_kaydet():
        nonlocal yazilan
        if yazilan is not None and uyg.kimlik:
            uyg.depo.not_yaz(uyg.kimlik, kitap_id, yazilan)
            yazilan = None

    async def not_degisti(e):
        nonlocal yazilan
        yazilan = metin = e.control.value
        await asyncio.sleep(1)
        if yazilan == metin:
            not_kaydet()

    def ciz():
        k = uyg.depo.kitap(uyg.kimlik, kitap_id)

        def yap(islem, deger):
            not_kaydet()
            islem(uyg.kimlik, kitap_id, deger)
            ciz()
            uyg.page.update()

        bilgiler = [("Kategori", k.kategori), ("İlk yayım" if not k.sahip else "Yıl", k.yil),
                    ("Sayfa", k.sayfa), ("Yayınevi", k.yayinevi), ("Dil", k.dil), ("ISBN", k.isbn)]
        govde.controls = [
            ft.Row([
                kapak(k, 190 if uyg.genis else 124, golge=True),
                ft.Column([
                    baslik(k.baslik, 34 if uyg.genis else 24), ft.Text(k.yazar, size=16),
                    *[soluk(f"{a}: {d}") for a, d in bilgiler if d],
                ], expand=True, spacing=4),
            ], spacing=32 if uyg.genis else 18, vertical_alignment=ft.CrossAxisAlignment.START),
            ft.Column([
                ft.Text("Okuma durumu", font_family="MetinKalin"),
                ft.Row([ft.Chip(label=ad, selected=k.okuma == d, bgcolor=ft.Colors.SURFACE_CONTAINER,
                                on_select=lambda e, d=d: yap(uyg.depo.okuma_yap,
                                                             None if k.okuma == d else d))
                        for d, ad in OKUMA_DURUMLARI.items()], wrap=True, spacing=8),
            ], spacing=8),
            ft.Column([
                ft.Text("Puanım", font_family="MetinKalin"),
                ft.Row([ft.IconButton(
                    icon=ft.Icons.STAR if (k.puan or 0) >= i else ft.Icons.STAR_BORDER,
                    icon_color=ft.Colors.PRIMARY, icon_size=30,
                    tooltip="Puanı kaldır" if k.puan == i else f"{i} puan ver",
                    on_click=lambda e, i=i: yap(uyg.depo.puan_ver, None if k.puan == i else i))
                    for i in range(1, 6)], spacing=0),
            ], spacing=4),
        ]
        if k.okuma == "okuyorum":
            etiket = ft.Text(_ilerleme_metni(k, k.ilerleme), font_family="MetinKalin")

            def kaydir(e):
                etiket.value = _ilerleme_metni(k, int(e.control.value))
                etiket.update()

            govde.controls.insert(2, ft.Column([
                etiket,
                ft.Slider(value=k.ilerleme, min=0, max=100, on_change=kaydir,
                          on_change_end=lambda e: uyg.depo.ilerleme_yaz(
                              uyg.kimlik, kitap_id, int(e.control.value))),
                ft.Row([ft.OutlinedButton("Kitabı bitirdim", icon=ft.Icons.CHECK,
                                          on_click=lambda e: yap(uyg.depo.okuma_yap, "okudum"))]),
            ], spacing=0))
        if k.aciklama:
            govde.controls.append(ft.Column([
                ft.Text("Açıklama", font_family="MetinKalin"),
                ft.Text(k.aciklama, size=15, selectable=True)], spacing=8))
        govde.controls.append(ft.TextField(
            label="Notlarım", value=k.notlar, multiline=True, min_lines=2, max_lines=8, max_length=3000, counter="",
            hint_text="Aklında kalan bir cümle, düşüncen…", on_change=not_degisti, on_blur=lambda e: not_kaydet()))
        govde.controls.append(ft.Column([
            ft.Text("Mağazada ara", font_family="MetinKalin"),
            soluk("Güncel fiyatı mağazanın kendi sayfasında görürsün.", 13),
            ft.Row([ft.OutlinedButton(ad, url=url) for ad, url in magaza_baglantilari(k)],
                   wrap=True, spacing=8, run_spacing=8)], spacing=8))

        yakin = oneri.benzerler(k, uyg.kitaplar())
        if yakin:
            govde.controls.append(raf("Benzer kitaplar", [
                uyg.karo(b, 124) for b in (yakin[:5] if uyg.genis else yakin)]))
        arka.gradient = ft.LinearGradient(
            [ft.Colors.with_opacity(0.5, palet(k)[0]), ft.Colors.with_opacity(0, palet(k)[0])],
            begin=ft.Alignment.TOP_CENTER, end=ft.Alignment.BOTTOM_CENTER)

        gorunum.appbar.actions = [ft.IconButton(
            icon=ft.Icons.FAVORITE if k.favori else ft.Icons.FAVORITE_BORDER,
            icon_color=ft.Colors.PRIMARY if k.favori else None,
            tooltip="Favorilerden çıkar" if k.favori else "Favorilere ekle",
            on_click=lambda e: yap(uyg.depo.favori_yap, not k.favori))]
        if k.sahip:
            gorunum.appbar.actions.append(ft.IconButton(
                ft.Icons.EDIT_OUTLINED, tooltip="Kitabı düzenle", on_click=lambda e: duzenle(k)))
            gorunum.appbar.actions.append(ft.IconButton(
                ft.Icons.DELETE_OUTLINE, tooltip="Kitabı sil", on_click=lambda e: sil_sor(k)))

    def duzenle(k):
        def bitti():
            ciz()
            uyg.page.update()

        not_kaydet()
        kitap_penceresi(uyg, k, bitti)

    def sil_sor(k):
        def sil(e):
            uyg.page.pop_dialog()
            uyg.depo.kitap_sil(uyg.kimlik, kitap_id)
            uyg.geri()
            uyg.bildir("Kitap silindi.")

        uyg.page.show_dialog(ft.AlertDialog(
            title="Kitap silinsin mi?",
            content=ft.Text(f"“{k.baslik}” ve ona verdiğin puan kalıcı olarak silinir."),
            actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                     ft.FilledButton("Sil", on_click=sil)]))

    gorunum = ft.View(
        route=f"/kitap/{kitap_id}", padding=0, data=not_kaydet, scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Geri", on_click=lambda e: uyg.geri()),
            bgcolor=ft.Colors.TRANSPARENT),
        extend_body_behind_appbar=True,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[ft.Stack([arka, ft.Container(ft.SafeArea(
            ft.Container(govde, width=760, padding=20)), alignment=ft.Alignment.TOP_CENTER)])],
    )
    ciz()
    return gorunum
