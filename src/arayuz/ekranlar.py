from collections import Counter

import flet as ft

from kitap.bulut import OturumBitti
from kitap.depo import KayitHatasi
from kitap.model import OKUMA_DURUMLARI, Kitap

from .alinti import alinti_karti
from .parcalar import baslik, bos_durum, izgara, soluk
from .tema import TEMALAR
from .yil import yil_gorunumu


def _sutun(*parcalar) -> ft.Column:
    return ft.Column(list(parcalar), spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


BOLUMLER = {**OKUMA_DURUMLARI, "favori": "Favoriler", "eklediklerim": "Eklediklerim", "alintilar": "Alıntılar"}


class Listem:
    def __init__(self, uyg):
        self.uyg, self.bolum = uyg, "okuyacagim"

    def _sec(self, bolum):
        self.bolum = bolum
        self.uyg.yenile()

    def ciz(self) -> ft.Control:
        hepsi = self.uyg.kitaplar()
        gruplar = {
            **{d: [k for k in hepsi if k.okuma == d] for d in OKUMA_DURUMLARI},
            "favori": [k for k in hepsi if k.favori],
            "eklediklerim": [k for k in hepsi if k.sahip],
            "alintilar": [(k, a) for k in hepsi for a in k.alintilar],
        }
        secim = ft.Row(
            [ft.Chip(label=f"{ad} ({len(gruplar[b])})", selected=b == self.bolum, show_checkmark=False,
                     bgcolor=ft.Colors.SURFACE_CONTAINER, on_select=lambda e, b=b: self._sec(b))
             for b, ad in BOLUMLER.items()],
            wrap=True, spacing=8, run_spacing=8,
        )
        secili = gruplar[self.bolum]
        if self.bolum == "alintilar":
            govde = ft.Column([alinti_karti(self.uyg, k, a, kaynak=True) for k, a in secili], spacing=12,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH) if secili else bos_durum(
                ft.Icons.FORMAT_QUOTE, "Henüz alıntın yok",
                "Bir kitabın sayfasında Alıntılar'ı seçip sevdiğin cümleyi ekle.")
        elif secili:
            govde = izgara([self.uyg.karo(k) for k in secili])
        elif self.bolum == "eklediklerim":
            govde = bos_durum(ft.Icons.LIBRARY_ADD, "Henüz kitap eklemedin",
                              "İnternette bulduğun ya da elle girdiğin kitaplar burada durur.",
                              ft.FilledButton("Kitap ekle", on_click=lambda e: kitap_penceresi(self.uyg)))
        else:
            govde = bos_durum(ft.Icons.BOOKMARK_BORDER, "Bu liste boş",
                              "Bir kitabın sayfasını açıp buraya ekleyebilirsin.",
                              ft.OutlinedButton("Kitaplara göz at", on_click=lambda e: self.uyg.sekme_ac(1)))
        return _sutun(
            ft.Row([baslik("Listem"),
                    ft.TextButton("Kitap ekle", icon=ft.Icons.ADD,
                                  on_click=lambda e: kitap_penceresi(self.uyg))],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            secim, govde)


def kitap_penceresi(uyg, mevcut: Kitap | None = None, bitti=None):
    """Yeni kitap ekler ya da kullanıcının eklediği `mevcut` kitabı düzenler."""
    m = mevcut or Kitap("", "")
    ad = ft.TextField(label="Kitap adı", value=m.baslik, autofocus=not mevcut)
    yazar = ft.TextField(label="Yazar", value=m.yazar)
    kategoriler = sorted({k.kategori for k in uyg.kitaplar()} | {"Genel"})
    kategori = ft.Dropdown(label="Kategori", value=m.kategori, expand=True,
                           options=[ft.DropdownOption(key=k, text=k) for k in kategoriler])

    def sayi(etiket, uzunluk, deger):
        return ft.TextField(label=etiket, value=str(deger or ""), expand=True, keyboard_type=ft.KeyboardType.NUMBER,
                            max_length=uzunluk, counter="", input_filter=ft.NumbersOnlyInputFilter())
    yil, sayfa = sayi("Yıl", 4, m.yil), sayi("Sayfa", 5, m.sayfa)
    konu = ft.TextField(label="Konular", value=", ".join(m.etiketler), hint_text="aşk, İstanbul, gizem",
                        helper="Virgülle ayır; önerileri iyileştirir.")
    aciklama = ft.TextField(label="Açıklama", value=m.aciklama, multiline=True, min_lines=2, max_lines=4)
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)

    def kaydet(e):
        k = Kitap(
            baslik=ad.value, yazar=yazar.value, kategori=kategori.value or "Genel",
            yil=int(yil.value) if yil.value else None,
            sayfa=int(sayfa.value) if sayfa.value else None, aciklama=aciklama.value.strip(),
            etiketler=[p.strip().replace("|", "") for p in konu.value.split(",") if p.strip()],
        )
        try:
            if mevcut:
                uyg.depo.kitap_duzenle(uyg.kimlik, mevcut.id, k)
            else:
                kimlik, yeni = uyg.depo.kitap_ekle(uyg.kimlik, k)
        except KayitHatasi as h:
            hata.value, hata.visible = str(h), True
            return uyg.page.update()
        uyg.page.pop_dialog()
        if mevcut:
            bitti()
            return uyg.bildir("Kitap güncellendi.")
        uyg.bildir("Kitap eklendi." if yeni else "Bu kitap zaten kitaplığında.")
        uyg.detay_ac(kimlik)

    uyg.page.show_dialog(ft.AlertDialog(
        title="Kitabı düzenle" if mevcut else "Kitap ekle", scrollable=True,
        content=ft.Column([ad, yazar, ft.Row([kategori]), ft.Row([yil, sayfa]), konu, aciklama, hata],
                          tight=True, spacing=14, width=380),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Kaydet", on_click=kaydet)],
    ))


def _hesap_penceresi(uyg, baslik_: str, alan: ft.TextField, denetle, islem, sonuc: str):
    """Tek alanlı hesap değişikliği: ad ya da şifre."""
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)
    kaydet = ft.FilledButton("Kaydet")

    async def tamam(e):
        metin = denetle(alan.value)
        if not metin:
            kaydet.disabled = True
            uyg.page.update()
            try:
                await islem(alan.value)
            except (KayitHatasi, OturumBitti) as h:
                metin = str(h) or "Oturumun bitmiş. Çıkış yapıp yeniden giriş yap."
        if metin:
            hata.value, hata.visible, kaydet.disabled = metin, True, False
            return uyg.page.update()
        uyg.page.pop_dialog()
        uyg.yenile()
        uyg.bildir(sonuc)

    kaydet.on_click = alan.on_submit = tamam
    uyg.page.show_dialog(ft.AlertDialog(
        title=baslik_, content=ft.Column([alan, hata], tight=True, width=360, spacing=10),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()), kaydet]))


def _ad_degistir(uyg):
    async def islem(ad):
        await uyg.bulut.ad_degistir(ad.strip())
        uyg.depo.bulut_hesabi(uyg.bulut.kimlik, ad.strip(), uyg.bulut.eposta)

    _hesap_penceresi(uyg, "Adını değiştir",
                     ft.TextField(label="Adın", value=uyg.depo.kullanici(uyg.kimlik)["ad"], max_length=40, counter=""),
                     lambda v: "" if v.strip() else "Adını yaz.", islem, "Adın değişti.")


def _sifre_degistir(uyg):
    _hesap_penceresi(uyg, "Şifreni değiştir",
                     ft.TextField(label="Yeni şifre", helper="En az 8 karakter", password=True,
                                  can_reveal_password=True, autofill_hints=ft.AutofillHint.NEW_PASSWORD),
                     lambda v: "" if len(v) >= 8 else "Şifre en az 8 karakter olmalı.",
                     lambda v: uyg.bulut.sifre_degistir(v), "Şifren değişti.")


def _tema_dugmesi(uyg, anahtar: str, tema, secili: bool, koyu: bool) -> ft.Control:
    ton = tema.koyu if koyu else tema.acik
    return ft.Container(
        width=132, border_radius=12, bgcolor=ton.zemin, padding=10, on_click=lambda e: uyg.tema_degistir(anahtar),
        border=ft.Border.all(3 if secili else 1, ft.Colors.PRIMARY if secili else ft.Colors.OUTLINE),
        content=ft.Column([
            ft.Container(height=30, border_radius=6, bgcolor=ton.bant),
            ft.Row([ft.Container(width=22, height=22, border_radius=11, bgcolor=r)
                    for r in (ton.ana, ton.ikinci, ton.secili)], spacing=6),
            ft.Text(tema.ad, color=ton.metin, font_family="MetinKalin"),
        ], spacing=8, tight=True))


def _hesap_sil_sor(uyg):
    hata = ft.Text("", color=ft.Colors.ERROR, visible=False)

    async def sil(e):
        try:
            await uyg.hesabi_sil()
        except (KayitHatasi, OturumBitti) as h:
            hata.value, hata.visible = str(h) or "Oturumun bitmiş. Yeniden giriş yapıp dene.", True
            return uyg.page.update()
        uyg.page.pop_dialog()

    uyg.page.show_dialog(ft.AlertDialog(
        title="Hesabın silinsin mi?",
        content=ft.Column([ft.Text("Hesabın, puanların ve bütün listelerin kalıcı olarak silinir. "
                                   "Bu işlem geri alınamaz."), hata], tight=True, width=360),
        actions=[ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Hesabımı sil", on_click=sil)]))


def hesap(uyg) -> ft.Control:
    kitaplar = uyg.kitaplar()
    puanlar = [k.puan for k in kitaplar if k.puan]
    okunan = [k for k in kitaplar if k.okuma == "okudum"]
    sayfalar = [k.sayfa for k in okunan if k.sayfa]
    sayfa_metni = f"{sum(sayfalar)}" if len(sayfalar) == len(okunan) else (
        f"{sum(sayfalar)} ({len(sayfalar)} kitaptan)" if sayfalar else "Bilinmiyor")
    satirlar = [
        ("Okuduğum kitap", str(len(okunan))),
        ("Okuduğum sayfa", sayfa_metni),
        ("Favori", str(sum(k.favori for k in kitaplar))),
        ("Ortalama puanım", f"{sum(puanlar) / len(puanlar):.1f}".replace(".", ",") + " / 5"
         if puanlar else "Henüz puan vermedin"),
    ]
    kullanici = uyg.depo.kullanici(uyg.kimlik)
    turler = Counter(k.kategori for k in kitaplar if k.okuma == "okudum" or k.favori or (k.puan or 0) >= 4)
    en_cok = max(turler.values(), default=1)
    zevk = ft.Column([
        ft.Text("Okuma zevkin", size=19, font_family="Baslik"),
        *[ft.Row([
            ft.Text(ad, width=120), ft.ProgressBar(
                value=n / en_cok, expand=True, bar_height=10, border_radius=5, color=ft.Colors.PRIMARY,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH),
            ft.Text(str(n), width=24, text_align=ft.TextAlign.RIGHT, font_family="MetinKalin"),
        ], spacing=12) for ad, n in turler.most_common(6)],
    ], spacing=12, visible=bool(turler))
    uye = bool(kullanici["bulut_id"])
    kimlik_karti = ft.Row([
        ft.CircleAvatar(content=ft.Text(kullanici["ad"][:1].upper(), size=26, font_family="Baslik",
                                        color=ft.Colors.ON_PRIMARY_CONTAINER),
                        radius=32, bgcolor=ft.Colors.PRIMARY_CONTAINER),
        ft.Column([baslik(kullanici["ad"]), soluk(kullanici["eposta"], visible=uye)],
                  spacing=0, tight=True, expand=True),
    ], spacing=16)
    icerik = _sutun(
        kimlik_karti,
        ft.Container(
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=10, padding=16,
            content=ft.Column([
                ft.Row([soluk(a), ft.Text(d, font_family="MetinKalin")],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN) for a, d in satirlar], spacing=12)),
        ft.Row([ft.OutlinedButton("Yıl özetim", icon=ft.Icons.CALENDAR_MONTH,
                                  on_click=lambda e: uyg.sayfa_ac(yil_gorunumu(uyg)))]),
        zevk,
        ft.Text("Görünüm", size=19, font_family="Baslik"),
        ft.Row([_tema_dugmesi(uyg, a, t, a == kullanici["tema"], bool(kullanici["koyu_tema"]))
                for a, t in TEMALAR.items()], wrap=True, spacing=12, run_spacing=12),
        ft.Switch(label="Koyu görünüm", value=bool(kullanici["koyu_tema"]),
                  on_change=lambda e: uyg.tema_degistir(koyu=e.control.value)),
        soluk("Kitapların ve puanların yalnızca bu tarayıcıda saklanır. Site verilerini silersen "
              "onlar da silinir.", 13, visible=uyg.tek_kisilik and not uye),
        soluk(uyg.esitleme, 13, visible=uye and bool(uyg.esitleme)),
        ft.Row([
            ft.OutlinedButton("Adını değiştir", icon=ft.Icons.EDIT_OUTLINED, on_click=lambda e: _ad_degistir(uyg)),
            ft.OutlinedButton("Şifreni değiştir", icon=ft.Icons.LOCK_OUTLINE, on_click=lambda e: _sifre_degistir(uyg)),
        ], wrap=True, visible=uye and bool(uyg.bulut)),
        ft.Row([
            ft.OutlinedButton("Çıkış yap", icon=ft.Icons.LOGOUT, visible=uye or not uyg.tek_kisilik,
                              on_click=lambda e: uyg.page.run_task(uyg.cikis_yap)),
            ft.TextButton("Hesabımı sil", visible=uye, on_click=lambda e: _hesap_sil_sor(uyg)),
        ], wrap=True),
    )
    icerik.width = 620 if uyg.genis else None
    return ft.Row([icerik]) if uyg.genis else icerik
