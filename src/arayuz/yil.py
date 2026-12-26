"""Yıl özeti sayfası ve görsel olarak kaydedilen kart."""

from datetime import date

import flet as ft

from kitap.gunluk import AYLAR, YilOzeti, ozetli_yillar, yil_ozeti

from .parcalar import baslik, bos_durum, soluk

USTU = ft.Colors.ON_PRIMARY_CONTAINER


def _kart(o: YilOzeti, ad: str) -> ft.Control:
    """Yalnızca yazı ve şekil: başka siteden gelen kapaklar tarayıcıda görsele çevrilemeyebilir."""
    def sayi(n, etiket):
        return ft.Column([ft.Text(n, size=44, font_family="Baslik", color=USTU),
                          ft.Text(etiket, size=15, color=USTU)], spacing=0, tight=True)

    en_cok = max(o.aylar)
    aylar = ft.Row([ft.Column([
        ft.Text(str(n) if n else "", size=13, color=USTU, font_family="MetinKalin"),
        ft.Container(width=16, height=max(3, 60 * n / en_cok), border_radius=4,
                     bgcolor=USTU if n else ft.Colors.with_opacity(0.35, USTU)),
        ft.Text(ay[:1], size=13, color=USTU)],
        spacing=4, alignment=ft.MainAxisAlignment.END, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        for ay, n in zip(AYLAR, o.aylar)], height=106, alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.END)
    ilk = [sayi(str(len(o.kitaplar)), "kitap")]
    if o.sayfa:
        ilk.append(sayi(f"{o.sayfa:,}".replace(",", "."), "sayfa"))
    if o.okunan_gun:
        ilk.append(sayi(str(o.okunan_gun), "okuma günü"))
    satirlar = [
        ft.Text(ad, size=15, color=USTU),
        ft.Text(f"{o.yil} okuma yılım", size=30, font_family="Baslik", color=USTU),
        ft.Row(ilk, spacing=26), aylar]
    if o.tur:
        satirlar.append(ft.Text(f"En çok okuduğum tür: {o.tur}", size=16, font_family="MetinKalin", color=USTU))
    if o.en_iyiler:
        satirlar.append(ft.Column([
            ft.Text("En sevdiklerim", size=16, font_family="MetinKalin", color=USTU),
            *[ft.Text(f"{k.baslik}, {k.yazar}", size=15, color=USTU, max_lines=2) for k in o.en_iyiler]],
            spacing=2, tight=True))
    satirlar.append(ft.Text("Kitap Tavsiye", size=13, color=USTU))
    return ft.Container(ft.Column(satirlar, spacing=18, tight=True), bgcolor=ft.Colors.PRIMARY_CONTAINER, padding=26)


def yil_gorunumu(uyg) -> ft.View:
    kitaplar, kayitlar = uyg.kitaplar(), uyg.depo.gunluk(uyg.kimlik)
    yillar = ozetli_yillar(kitaplar, date.today())
    govde = ft.Column(spacing=20, width=520, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    def ciz(yil):
        o = yil_ozeti(kitaplar, kayitlar, yil)
        govde.controls = [baslik("Yıl özetim")]
        if len(yillar) > 1:
            govde.controls.append(ft.Row([
                ft.Chip(label=str(y), selected=y == yil, show_checkmark=False, bgcolor=ft.Colors.SURFACE_CONTAINER,
                        on_select=lambda e, y=y: sec(y)) for y in reversed(yillar)],
                scroll=ft.ScrollMode.AUTO, spacing=8))
        if not o.kitaplar:
            govde.controls.append(bos_durum(
                ft.Icons.CALENDAR_MONTH, f"{yil} için biten kitap yok",
                "Bir kitabı “Okudum” yapıp bitirdiğin tarihi seçince özetin burada oluşur."))
            return
        kart = ft.Screenshot(_kart(o, uyg.depo.kullanici(uyg.kimlik)["ad"]))
        dugme = ft.FilledButton("Görsel olarak kaydet" if uyg.genis else "Paylaş ya da kaydet",
                                icon=ft.Icons.DOWNLOAD if uyg.genis else ft.Icons.IOS_SHARE)

        async def paylas(e):
            dugme.disabled = True
            dugme.update()
            ad = f"{yil}-okuma-ozetim.png"
            try:
                resim = await kart.capture(pixel_ratio=3)
                try:
                    if uyg.genis:
                        raise RuntimeError("bilgisayarda doğrudan indirilir")
                    await ft.Share().share_files([ft.ShareFile.from_bytes(resim, name=ad, mime_type="image/png")])
                except RuntimeError:
                    await ft.FilePicker().save_file(file_name=ad, src_bytes=resim)
            except RuntimeError:
                uyg.bildir("Görsel kaydedilemedi. Ekran görüntüsü alabilirsin.")
            dugme.disabled = False
            uyg.page.update()

        dugme.on_click = paylas
        eksik = len(o.kitaplar) - o.sayfasi_bilinen
        govde.controls += [
            ft.Container(kart, border_radius=20, clip_behavior=ft.ClipBehavior.ANTI_ALIAS),
            soluk(f"{eksik} kitabın sayfa sayısı yok. Kitabın sayfasından yazarsan toplama girer.", 13, visible=bool(eksik)),
            ft.Row([dugme]),
            baslik("Bitirdiklerim", 19),
            ft.Row([uyg.karo(k, 110) for k in o.kitaplar], wrap=True, spacing=14, run_spacing=20,
                   vertical_alignment=ft.CrossAxisAlignment.START)]

    def sec(yil):
        ciz(yil)
        uyg.page.update()

    ciz(yillar[-1])
    return ft.View(
        route="/yil", padding=0, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        appbar=ft.AppBar(leading=ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Geri", on_click=lambda e: uyg.geri()),
                         bgcolor=ft.Colors.TRANSPARENT),
        controls=[ft.SafeArea(ft.Container(govde, padding=20))])
