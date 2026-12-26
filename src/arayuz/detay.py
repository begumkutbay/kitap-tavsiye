import asyncio
from datetime import date, datetime, timedelta

import flet as ft

from kitap import oneri
from kitap.gunluk import kalan_gun, tarih_yaz
from kitap.internet import magaza_baglantilari
from kitap.model import OKUMA_DURUMLARI

from .alinti import alinti_karti, alinti_penceresi
from .ekranlar import kitap_penceresi
from .gunluk import sayfa_sayisi_sor, sayfa_sor
from .kapak import kapak, palet
from .parcalar import baslik, raf, soluk


def _ilerleme_metni(k, yuzde: float) -> str:
    if k.sayfa:
        return f"{round(k.sayfa * yuzde / 100)}. sayfadasın (%{round(yuzde)})"
    return f"%{round(yuzde)} okundu"


def detay_gorunumu(uyg, kitap_id: int) -> ft.View:
    arka = ft.Container(height=300, left=0, right=0, top=0)
    govde = ft.Column(spacing=24, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    bolum = "hakkinda"
    yazilan = {}  # henüz kaydedilmemiş not ve özet: {kaydeden işlev: metin}

    def yaziyi_kaydet():
        while yazilan and uyg.kimlik:
            yaz, metin = yazilan.popitem()
            yaz(uyg.kimlik, kitap_id, metin)

    def yazi_alani(etiket, deger, yaz, ipucu, uzunluk, satir):
        async def degisti(e):
            yazilan[yaz] = metin = e.control.value
            await asyncio.sleep(1)
            if yazilan.get(yaz) == metin:
                yaziyi_kaydet()

        return ft.Column([
            ft.TextField(label=etiket, value=deger, multiline=True, min_lines=satir, max_lines=18, max_length=uzunluk,
                         counter="", hint_text=ipucu, on_change=degisti, on_blur=lambda e: yaziyi_kaydet()),
            soluk("Yazdıkça kaydedilir.", 13)], spacing=6)

    def ciz():
        k = uyg.depo.kitap(uyg.kimlik, kitap_id)

        def yap(islem, deger):
            yaziyi_kaydet()
            islem(uyg.kimlik, kitap_id, deger)
            ciz()
            uyg.page.update()

        bilgiler = [("Kategori", k.kategori), ("İlk yayım" if not k.sahip else "Yıl", k.yil),
                    ("Sayfa", k.sayfa), ("Yayınevi", k.yayinevi), ("Dil", k.dil), ("ISBN", k.isbn)]
        def bolum_sec(b):
            nonlocal bolum
            yaziyi_kaydet()
            bolum = b
            ciz()
            uyg.page.update()

        govde.controls = [
            ft.Row([
                kapak(k, 190 if uyg.genis else 124, golge=True),
                ft.Column([
                    baslik(k.baslik, 34 if uyg.genis else 24), ft.Text(k.yazar, size=16),
                    *[soluk(f"{a}: {d}") for a, d in bilgiler if d],
                    ft.Row([ft.TextButton("Sayfa sayısını düzelt" if k.sayfa else "Sayfa sayısını yaz",
                                          visible=not k.sahip, style=ft.ButtonStyle(padding=0),
                                          on_click=lambda e: sayfa_sayisi_sor(uyg, k, yenile))]),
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

            kalan = kalan_gun(k, uyg.depo.gunluk(uyg.kimlik), date.today())
            govde.controls.insert(2, ft.Column([
                etiket,
                ft.Slider(value=k.ilerleme, min=0, max=100, on_change=kaydir,
                          on_change_end=lambda e: uyg.depo.ilerleme_yaz(
                              uyg.kimlik, kitap_id, int(e.control.value))),
                soluk(f"Bu hızla yaklaşık {kalan} günde biter.", visible=bool(kalan)),
                ft.Row([
                    ft.FilledButton("Okuduğum sayfayı yaz", icon=ft.Icons.EDIT_CALENDAR,
                                    on_click=lambda e: sayfa_sor(uyg, [k], yenile)),
                    ft.OutlinedButton("Kitabı bitirdim", icon=ft.Icons.CHECK,
                                      on_click=lambda e: yap(uyg.depo.okuma_yap, "okudum"))], wrap=True, spacing=8),
            ], spacing=6))
        elif k.okuma == "okudum":
            govde.controls.insert(2, ft.Row([
                ft.Text(f"{tarih_yaz(k.bitis)} tarihinde bitirdin." if k.bitis else "Bitirdiğin tarih yazılı değil."),
                ft.TextButton("Değiştir" if k.bitis else "Tarih ekle", on_click=lambda e: tarih_sor(k)),
                ft.TextButton("Hatırlamıyorum", visible=bool(k.bitis),
                              on_click=lambda e: yap(uyg.depo.bitis_yaz, None)),
            ], wrap=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER))
        adet = f" ({len(k.alintilar)})" if k.alintilar else ""
        govde.controls.append(ft.Row([
            ft.Chip(label=ad, selected=b == bolum, show_checkmark=False, bgcolor=ft.Colors.SURFACE_CONTAINER,
                    on_select=lambda e, b=b: bolum_sec(b))
            for b, ad in {"hakkinda": "Kitap", "ozet": "Özetim", "alinti": "Alıntılar" + adet,
                          "not": "Notum"}.items()], scroll=ft.ScrollMode.AUTO, spacing=8))
        if bolum == "ozet":
            govde.controls.append(yazi_alani(
                "Özetim", k.ozetim, uyg.depo.ozet_yaz, "Kitabı kendi cümlelerinle anlat…", 10000, 6))
        elif bolum == "alinti":
            govde.controls.append(ft.Column([
                *[alinti_karti(uyg, k, a, yenile) for a in k.alintilar],
                soluk("Sevdiğin cümleleri burada biriktir.", visible=not k.alintilar),
                ft.Row([ft.FilledButton("Alıntı ekle", icon=ft.Icons.ADD,
                                        on_click=lambda e: alinti_penceresi(uyg, k, None, yenile))]),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
        elif bolum == "not":
            govde.controls.append(yazi_alani(
                "Notum", k.notlar, uyg.depo.not_yaz, "Düşüncen, hatırlamak istediğin bir şey…", 3000, 4))
        else:
            if k.aciklama:
                govde.controls.append(ft.Text(k.aciklama, size=15, selectable=True))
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

    def yenile():
        ciz()
        uyg.page.update()

    def duzenle(k):
        yaziyi_kaydet()
        kitap_penceresi(uyg, k, yenile)

    def tarih_sor(k):
        def secildi(e):
            # Takvim yerel gece yarısını UTC olarak verebilir; yarım gün eklemek doğru güne düşürür.
            uyg.depo.bitis_yaz(uyg.kimlik, kitap_id, (e.control.value + timedelta(hours=12)).date())
            yenile()

        bugun = datetime.now()
        uyg.page.show_dialog(ft.DatePicker(
            value=datetime.fromisoformat(k.bitis) if k.bitis else bugun, last_date=bugun,
            help_text="Ne zaman bitirdin?", cancel_text="Vazgeç", confirm_text="Kaydet", on_change=secildi))

    def sil_sor(k):
        def sil(e):
            uyg.page.pop_dialog()
            uyg.depo.kitap_sil(uyg.kimlik, kitap_id)
            uyg.geri()
            uyg.bildir("Kitap silindi.")

        uyg.page.show_dialog(ft.AlertDialog(
            title="Kitap silinsin mi?",
            content=ft.Text(f"“{k.baslik}”, puanın, özetin, alıntıların ve notların kalıcı olarak silinir."),
            actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                     ft.FilledButton("Sil", on_click=sil)]))

    gorunum = ft.View(
        route=f"/kitap/{kitap_id}", padding=0, data=yaziyi_kaydet, scroll=ft.ScrollMode.AUTO,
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
