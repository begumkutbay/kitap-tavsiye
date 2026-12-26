from collections import Counter
from datetime import date

import flet as ft

from kitap import oneri

from .gunluk import gunluk_karti
from .kapak import kapak
from .parcalar import baslik, izgara, raf, soluk
from .yil import yil_gorunumu


def ana_sayfa(uyg) -> ft.Control:
    kitaplar = uyg.kitaplar()
    ad = uyg.depo.kullanici(uyg.kimlik)["ad"]
    oneriler = oneri.oner(kitaplar, 30)
    bolumler: list[ft.Control] = [_karsilama(uyg, ad, kitaplar)]

    okunan = [k for k in kitaplar if k.okuma == "okuyorum"]
    if oneriler:
        bolumler.append(_vitrin(uyg, oneriler[0]))
    else:
        bolumler.append(_tanisma(uyg, kitaplar))
    if okunan:
        bolumler.append(ft.Column([
            baslik("Okumaya devam et", 19),
            ft.ResponsiveRow([_devam_karti(uyg, k) for k in okunan[:4]], spacing=12, run_spacing=12),
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))

    if gunluk := gunluk_karti(uyg, okunan):
        bolumler.append(gunluk)
    if oneriler:
        bolumler.append(_hedef(uyg, kitaplar))
    bolumler.append(_kategoriler(uyg, kitaplar))

    # Önerileri, onları doğuran kitaba göre raflara ayır.
    # Zayıf eşleşmeler rafı doldurmasın.
    kalan = [o for o in oneriler[1:] if o.skor >= oneriler[0].skor * 0.15]
    gruplar: dict[int, list] = {}
    for o in kalan:
        gruplar.setdefault(o.kaynak.id, []).append(o)
    raflar = sorted((g for g in gruplar.values() if len(g) >= 3), key=len, reverse=True)[:3]
    raftaki = {id(o) for g in raflar for o in g}
    for g in raflar:
        bolumler.append(raf(f"“{g[0].kaynak.baslik}” sevdiğin için", uyg.raf_karolari([o.kitap for o in g])))
    digerleri = [o.kitap for o in kalan if id(o) not in raftaki]
    if digerleri:
        bolumler.append(raf("Bunlar da sana göre", uyg.raf_karolari(digerleri)))
    return ft.Column(bolumler, spacing=30, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def _karsilama(uyg, ad: str, kitaplar) -> ft.Control:
    ustu = ft.Colors.ON_PRIMARY_CONTAINER

    def sayi(n, etiket):
        return ft.Column([
            ft.Text(str(n), size=28, font_family="Baslik", color=ustu),
            ft.Text(etiket, size=14, color=ustu)], spacing=0, tight=True)

    selam = ft.Column([
        ft.Text(f"Merhaba, {ad}", size=32 if uyg.genis else 26, font_family="Baslik", color=ustu),
        ft.Text("Bugün ne okuyoruz?", size=16, color=ustu)], spacing=2, tight=True, expand=uyg.genis or None)
    sayilar = ft.Row([
        sayi(sum(k.okuma == "okudum" for k in kitaplar), "okudum"),
        sayi(sum(k.okuma == "okuyorum" for k in kitaplar), "okuyorum"),
        sayi(sum(k.okuma == "okuyacagim" for k in kitaplar), "sırada"),
        sayi(sum(k.favori for k in kitaplar), "favori")], spacing=32 if uyg.genis else 24)
    ic = ft.Row([selam, sayilar]) if uyg.genis else ft.Column([selam, sayilar], spacing=16, tight=True)
    return ft.Container(ic, bgcolor=ft.Colors.PRIMARY_CONTAINER, border_radius=20,
                        padding=ft.Padding.symmetric(vertical=26, horizontal=30) if uyg.genis else 20)


def _hedef(uyg, kitaplar) -> ft.Control:
    """Bu yıl bitirilen kitap sayısı ve kullanıcının koyduğu hedef."""
    yil = str(date.today().year)
    biten = sum(k.okuma == "okudum" and (k.bitis or "").startswith(yil) for k in kitaplar)
    hedef = uyg.depo.kullanici(uyg.kimlik)["hedef"]
    if not hedef:
        ana, alt = f"{yil} okuma hedefin", "Bu yıl kaç kitap bitirmek istersin?"
    elif biten >= hedef:
        ana, alt = f"{yil} hedefini tamamladın", f"{biten} kitap bitirdin, hedefin {hedef} idi."
    else:
        ana, alt = f"{yil} hedefin: {hedef} kitap", f"{biten} kitap bitirdin, {hedef - biten} kaldı."
    satirlar = [ft.Text(ana, size=16, font_family="MetinKalin"), soluk(alt)]
    if hedef:
        satirlar.append(ft.ProgressBar(value=min(1, biten / hedef), bar_height=8, border_radius=4,
                                       color=ft.Colors.SECONDARY, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST))
    satirlar.append(ft.Row([
        ft.OutlinedButton("Yıl özetim", on_click=lambda e: uyg.sayfa_ac(yil_gorunumu(uyg))),
        ft.TextButton("Hedefi değiştir" if hedef else "Hedef koy", on_click=lambda e: _hedef_sor(uyg, hedef)),
    ], wrap=True, spacing=8))
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=14, padding=16,
        content=ft.Row([
            ft.Icon(ft.Icons.EMOJI_EVENTS_OUTLINED if biten < (hedef or 1) else ft.Icons.EMOJI_EVENTS,
                    color=ft.Colors.PRIMARY, size=30),
            ft.Column(satirlar, spacing=6, tight=True, expand=True),
        ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.START))


def _hedef_sor(uyg, hedef: int):
    alan = ft.TextField(label="Kitap sayısı", value=str(hedef or ""), autofocus=True, max_length=3, counter="",
                        keyboard_type=ft.KeyboardType.NUMBER, input_filter=ft.NumbersOnlyInputFilter(),
                        helper="Boş bırakırsan hedef kalkar.")

    def kaydet(e):
        uyg.depo.hedef_kaydet(uyg.kimlik, int(alan.value or 0))
        uyg.page.pop_dialog()
        uyg.yenile()

    alan.on_submit = kaydet
    uyg.page.show_dialog(ft.AlertDialog(
        title="Yıllık okuma hedefi", content=ft.Column([alan], tight=True, width=320),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Kaydet", on_click=kaydet)]))


KATEGORI_GORUNUMU = {
    "Roman": ("#D8344F", ft.Icons.MENU_BOOK), "Klasik": ("#6B3FA0", ft.Icons.ACCOUNT_BALANCE),
    "Polisiye": ("#25495E", ft.Icons.FINGERPRINT), "Bilim Kurgu": ("#1F5FD0", ft.Icons.ROCKET_LAUNCH),
    "Fantastik": ("#0B7567", ft.Icons.AUTO_FIX_HIGH), "Kişisel Gelişim": ("#B4530A", ft.Icons.PSYCHOLOGY),
    "Tarih": ("#7A4B2A", ft.Icons.HOURGLASS_BOTTOM), "Çocuk": ("#B3297F", ft.Icons.TOYS),
}


def _kategoriler(uyg, kitaplar) -> ft.Control:
    sayilar = Counter(k.kategori for k in kitaplar)

    def kutu(ad, n):
        renk, ikon = KATEGORI_GORUNUMU.get(ad, ("#4A5568", ft.Icons.BOOK))
        return ft.Container(
            col={"xs": 6, "md": 3}, height=76, bgcolor=renk, border_radius=14, ink=True,
            padding=ft.Padding.symmetric(horizontal=14), on_click=lambda e: uyg.kategori_ac(ad),
            content=ft.Row([
                ft.Column([ft.Text(ad, size=16, font_family="MetinKalin", color="#FFFFFF", max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS),
                           ft.Text(f"{n} kitap", size=13, color="#FFFFFF")],
                          spacing=0, expand=True, alignment=ft.MainAxisAlignment.CENTER),
                ft.Icon(ikon, color="#FFFFFF", size=28)]))

    return ft.Column([
        baslik("Türlere göz at", 19),
        ft.ResponsiveRow([kutu(a, n) for a, n in sayilar.items()], spacing=12, run_spacing=12),
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def _vitrin(uyg, o) -> ft.Control:
    k = o.kitap
    genis = uyg.genis

    def listeye(e):
        uyg.depo.okuma_yap(uyg.kimlik, k.id, "okuyacagim")
        uyg.yenile()
        uyg.bildir(f"“{k.baslik}” okuma listene eklendi.")

    return ft.Container(
        border_radius=16, padding=28 if genis else 18, on_click=lambda e: uyg.detay_ac(k.id),
        bgcolor=ft.Colors.SECONDARY_CONTAINER,
        content=ft.Row([
            kapak(k, 170 if genis else 112, golge=True),
            ft.Column([
                ft.Text("Sıradaki kitabın", size=14, font_family="MetinKalin"),
                baslik(k.baslik, 32 if genis else 22, max_lines=3, overflow=ft.TextOverflow.ELLIPSIS),
                ft.Text(k.yazar, size=15),
                ft.Text(k.aciklama, size=15, max_lines=3, overflow=ft.TextOverflow.ELLIPSIS, visible=genis),
                ft.Text(o.neden, size=14, font_family="MetinKalin", max_lines=3),
                ft.Row([ft.FilledButton("Listeme ekle", icon=ft.Icons.BOOKMARK_ADD_OUTLINED, on_click=listeye)]),
            ], expand=True, spacing=8 if genis else 5, tight=True),
        ], spacing=28 if genis else 18, vertical_alignment=ft.CrossAxisAlignment.CENTER),
    )


def _tanisma(uyg, kitaplar) -> ft.Control:
    return ft.Column([
        ft.Text("Hangilerini sevdin?", size=20, font_family="Baslik"),
        soluk("Birkaç kitabın kalbine dokun, önerilerin hemen burada belirsin.", 15),
        izgara([uyg.karo(k) for k in oneri.baslangic_secimi(kitaplar, 16 if uyg.genis else 12)]),
    ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def _devam_karti(uyg, k) -> ft.Control:
    metin = f"%{round(k.ilerleme)}"
    if k.sayfa:
        metin = f"{k.okunan_sayfa} / {k.sayfa} sayfa"
    return ft.Container(
        col={"xs": 12, "md": 6}, bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=12, padding=14,
        on_click=lambda e: uyg.detay_ac(k.id),
        content=ft.Row([
            kapak(k, 60),
            ft.Column([
                ft.Text(k.baslik, size=16, font_family="MetinKalin", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                soluk(k.yazar, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ft.ProgressBar(value=k.ilerleme / 100, bar_height=6, border_radius=3,
                               color=ft.Colors.SECONDARY, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST),
                soluk(metin if k.ilerleme else "Kitabı açıp nerede kaldığını işaretle", 13),
            ], expand=True, spacing=6, tight=True),
        ], spacing=14, vertical_alignment=ft.CrossAxisAlignment.CENTER))
