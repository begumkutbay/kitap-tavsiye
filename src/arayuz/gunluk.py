"""Ana sayfadaki okuma günlüğü ve günlük sayfa girişi."""

from datetime import date, timedelta

import flet as ft

from kitap.gunluk import gunluk_toplam, seri

from .parcalar import baslik, soluk

GUNLER = ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")


def gunluk_karti(uyg, okunan) -> ft.Control | None:
    kayitlar = uyg.depo.gunluk(uyg.kimlik)
    if not okunan and not kayitlar:
        return None
    bugun = date.today()
    toplam, n = gunluk_toplam(kayitlar), seri(kayitlar, bugun)
    bugunku = toplam[bugun.isoformat()]
    if bugunku:
        alt = f"Bugün {bugunku} sayfa okudun."
    else:
        alt = "Bugün okursan seri sürer." if n else "Her gün birkaç sayfa yaz, serin başlasın."
    hafta = [bugun - timedelta(i) for i in range(6, -1, -1)]
    en_cok = max([toplam[g.isoformat()] for g in hafta] + [1])

    def cubuk(gun):
        s = toplam[gun.isoformat()]
        return ft.Column([
            ft.Text(str(s) if s else "", size=13, font_family="MetinKalin"),
            ft.Container(height=max(4, 52 * s / en_cok), width=22, border_radius=5,
                         bgcolor=ft.Colors.SECONDARY if s else ft.Colors.SURFACE_CONTAINER_HIGHEST),
            ft.Text(GUNLER[gun.weekday()], size=13, color=None if gun == bugun else ft.Colors.ON_SURFACE_VARIANT,
                    font_family="MetinKalin" if gun == bugun else None),
        ], spacing=4, alignment=ft.MainAxisAlignment.END, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    yazi = ft.Column([
        ft.Text(f"{n} gündür okuyorsun" if n > 1 else "Okuma günlüğün", size=16, font_family="MetinKalin"),
        soluk(alt),
        ft.Row([ft.FilledButton("Okuduğum sayfayı yaz", icon=ft.Icons.EDIT_CALENDAR, visible=bool(okunan),
                                on_click=lambda e: sayfa_sor(uyg, okunan, uyg.yenile))]),
    ], spacing=6, tight=True, expand=uyg.genis or None)
    cubuklar = ft.Row([cubuk(g) for g in hafta], height=100, vertical_alignment=ft.CrossAxisAlignment.END,
                      alignment=ft.MainAxisAlignment.SPACE_BETWEEN, spacing=14)
    return ft.Column([
        baslik("Bu hafta", 19),
        ft.Container(bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=14, padding=16,
                     content=ft.Row([yazi, cubuklar], vertical_alignment=ft.CrossAxisAlignment.CENTER) if uyg.genis
                     else ft.Column([yazi, cubuklar], spacing=12, tight=True)),
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def sayfa_sayisi_sor(uyg, k, bitti):
    alan = ft.TextField(label="Elindeki baskı kaç sayfa?", value=str(k.sayfa or ""), autofocus=True, max_length=5,
                        counter="", keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter())

    def kaydet(e):
        uyg.depo.sayfa_sayisi_yaz(uyg.kimlik, k.id, int(alan.value or 0))
        uyg.page.pop_dialog()
        bitti()

    alan.on_submit = kaydet
    uyg.page.show_dialog(ft.AlertDialog(
        title="Sayfa sayısı", content=ft.Column([alan], tight=True, width=320),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Kaydet", on_click=kaydet)]))


def sayfa_sor(uyg, kitaplar, bitti):
    """Bugün ya da dün kaç sayfa okunduğunu sorar."""
    bugun = date.today()
    secim = {"kitap": kitaplar[0].id, "gun": bugun}
    alan = ft.TextField(label="Kaç sayfa okudun?", autofocus=True, max_length=4, counter="",
                        keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter())
    toplam = ft.TextField(label="Kitap toplam kaç sayfa?", helper="Yazarsan nerede kaldığını hesaplar.",
                          max_length=5, counter="", keyboard_type=ft.KeyboardType.NUMBER,
                          input_filter=ft.NumbersOnlyInputFilter())
    gunler = ft.Row(spacing=8)

    def doldur():
        kayit = next((k.sayfa for k in uyg.depo.gunluk(uyg.kimlik)
                      if k.kitap_id == secim["kitap"] and k.tarih == secim["gun"].isoformat()), None)
        alan.value = str(kayit or "")
        toplam.visible = not next(k.sayfa for k in kitaplar if k.id == secim["kitap"])
        alan.helper = "O gün okuduğun toplam sayfa. Silmek için boş bırak." if kayit else "O gün okuduğun toplam sayfa."
        gunler.controls = [ft.Chip(label=ad, selected=g == secim["gun"], bgcolor=ft.Colors.SURFACE_CONTAINER,
                                   on_select=lambda e, g=g: sec("gun", g))
                           for ad, g in (("Bugün", bugun), ("Dün", bugun - timedelta(1)))]

    def sec(alan_adi, deger):
        secim[alan_adi] = deger
        doldur()
        uyg.page.update()

    def kaydet(e):
        if toplam.visible and toplam.value:
            uyg.depo.sayfa_sayisi_yaz(uyg.kimlik, secim["kitap"], int(toplam.value))
        uyg.depo.gunluk_yaz(uyg.kimlik, secim["kitap"], secim["gun"], int(alan.value or 0))
        uyg.page.pop_dialog()
        bitti()
        uyg.bildir("Günlüğüne yazıldı." if alan.value else "Kayıt silindi.")

    alan.on_submit = kaydet
    doldur()
    icerik = [gunler, alan, toplam]
    if len(kitaplar) > 1:
        icerik.insert(0, ft.Dropdown(
            label="Kitap", value=str(kitaplar[0].id), width=320, on_select=lambda e: sec("kitap", int(e.control.value)),
            options=[ft.DropdownOption(key=str(k.id), text=k.baslik) for k in kitaplar]))
    uyg.page.show_dialog(ft.AlertDialog(
        title=kitaplar[0].baslik if len(kitaplar) == 1 else "Okuduğun sayfa", scrollable=True,
        content=ft.Column(icerik, tight=True, spacing=14, width=320),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Kaydet", on_click=kaydet)]))
