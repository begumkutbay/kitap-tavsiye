import flet as ft

from kitap import filtre, internet

from .parcalar import baslik, bos_durum, izgara, kitap_karosu, soluk


class Kesfet:
    """Katalogda arama ve filtreleme, istenirse internette arama."""

    def __init__(self, uyg):
        self.uyg = uyg
        self.filtre = filtre.Filtre()
        self.arama_no = 0
        self.kutu = ft.TextField(
            hint_text="Kitap, yazar veya konu ara", prefix_icon=ft.Icons.SEARCH, expand=True,
            on_change=self._yazildi, on_submit=self._internette_ara,
        )
        self.filtre_dugme = ft.IconButton(on_click=self._filtre_ac)
        self.kategoriler = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)
        self.sonuc = ft.Column(spacing=14)
        self.icerik = ft.Column(
            [baslik("Keşfet"), ft.Row([self.kutu, self.filtre_dugme]), self.kategoriler, self.sonuc],
            spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def ciz(self) -> ft.Control:
        self._yerel_goster()
        return self.icerik

    def kategori_ayarla(self, ad: str):
        self.kutu.value = ""
        self.filtre = filtre.Filtre(kategori=ad)

    def _yazildi(self, e):
        self.filtre.metin = self.kutu.value
        self._yerel_goster()
        self.uyg.page.update()

    def _kategori_sec(self, ad):
        self.filtre.kategori = ad
        self._yerel_goster()
        self.uyg.page.update()

    def _yerel_goster(self):
        self.arama_no += 1  # süren internet araması varsa sonucu artık geçersiz
        hepsi = self.uyg.kitaplar()
        adlar = list(dict.fromkeys(k.kategori for k in hepsi))
        if self.filtre.kategori not in adlar:
            self.filtre.kategori = None
        self.kategoriler.controls = [
            ft.Chip(label=ad or "Hepsi", selected=self.filtre.kategori == ad, show_checkmark=False,
                    bgcolor=ft.Colors.SURFACE_CONTAINER, on_select=lambda e, a=ad: self._kategori_sec(a))
            for ad in [None, *adlar]
        ]
        n = self.filtre.ek_filtre_sayisi
        self.filtre_dugme.icon = ft.Icons.FILTER_ALT if n else ft.Icons.TUNE
        self.filtre_dugme.icon_color = ft.Colors.PRIMARY if n else None
        self.filtre_dugme.tooltip = f"Filtrele ve sırala ({n} filtre açık)" if n else "Filtrele ve sırala"

        bulunan = filtre.uygula(hepsi, self.filtre)
        internet_dugme = ft.OutlinedButton(
            "İnternette ara", icon=ft.Icons.PUBLIC, on_click=self._internette_ara,
            visible=bool(self.filtre.metin.strip()),
        )
        if bulunan:
            self.sonuc.controls = [
                ft.Row([soluk(f"{len(bulunan)} kitap"), internet_dugme],
                       alignment=ft.MainAxisAlignment.SPACE_BETWEEN, height=40),
                izgara([self.uyg.karo(k) for k in bulunan]),
            ]
        elif self.filtre.metin.strip() and not n:
            self.sonuc.controls = [bos_durum(
                ft.Icons.SEARCH_OFF, "Kitaplığında bulunamadı",
                "Google Books ve Open Library'de arayabilirsin.", internet_dugme)]
        else:
            self.sonuc.controls = [bos_durum(
                ft.Icons.FILTER_ALT_OFF, "Bu filtrelere uyan kitap yok", "Filtreleri gevşetmeyi dene.",
                ft.OutlinedButton("Filtreleri temizle", on_click=self._temizle))]

    def _temizle(self, e=None):
        self.filtre = filtre.Filtre(metin=self.kutu.value)
        self._yerel_goster()
        self.uyg.page.update()

    async def _internette_ara(self, e):
        sorgu = self.kutu.value.strip()
        if not sorgu:
            return
        self.arama_no += 1
        no = self.arama_no
        geri = ft.TextButton("Kitaplığıma dön", icon=ft.Icons.ARROW_BACK, on_click=self._geri)
        self.sonuc.controls = [
            geri, ft.Row([ft.ProgressRing(width=20, height=20), soluk("İnternette aranıyor…")])]
        self.uyg.page.update()
        try:
            bulunan = await internet.ara(sorgu)
        except internet.AramaHatasi as h:
            icerik = bos_durum(ft.Icons.WIFI_OFF, "Arama yapılamadı", str(h),
                               ft.OutlinedButton("Yeniden dene", on_click=self._internette_ara))
        else:
            icerik = izgara([
                kitap_karosu(k, self.uyg.karo_eni, tikla=lambda e, k=k: self._ekle(k),
                             eylem=ft.IconButton(ft.Icons.ADD, tooltip="Kitaplığıma ekle", icon_size=18,
                                                 icon_color="#FFFFFF", bgcolor="#99151527", width=36, height=36,
                                                 padding=0, on_click=lambda e, k=k: self._ekle(k)))
                for k in bulunan
            ]) if bulunan else bos_durum(
                ft.Icons.SEARCH_OFF, "Sonuç yok", "Farklı bir yazımla ya da yalnızca yazar adıyla dene.")
        if no == self.arama_no:
            self.sonuc.controls = [geri, icerik]
            self.uyg.page.update()

    def _ekle(self, k):
        kimlik, yeni = self.uyg.depo.kitap_ekle(self.uyg.kimlik, k)
        self.uyg.bildir("Kitaplığına eklendi." if yeni else "Bu kitap zaten kitaplığında.")
        self.uyg.detay_ac(kimlik)

    def _geri(self, e):
        self._yerel_goster()
        self.uyg.page.update()

    def _filtre_ac(self, e):
        f, page = self.filtre, self.uyg.page
        siralama = ft.Dropdown(
            label="Sıralama", value=f.siralama, expand=True,
            options=[ft.DropdownOption(key=a, text=m) for a, m in filtre.SIRALAMALAR.items()])
        sayfa = ft.Dropdown(
            label="Sayfa sayısı", value=f.sayfa, expand=True,
            options=[ft.DropdownOption(key=a, text=m[0]) for a, m in filtre.SAYFA_ARALIKLARI.items()])
        puan = ft.Dropdown(
            label="Verdiğim puan", value=str(f.min_puan), expand=True,
            options=[ft.DropdownOption(key="0", text="Hepsi")]
            + [ft.DropdownOption(key=str(i), text=f"En az {i}") for i in range(1, 6)])

        def yil(etiket, deger):
            return ft.TextField(label=etiket, value="" if deger is None else str(deger), expand=True,
                                keyboard_type=ft.KeyboardType.NUMBER, max_length=4, counter="",
                                input_filter=ft.NumbersOnlyInputFilter())
        ilk, son = yil("En eski yıl", f.min_yil), yil("En yeni yıl", f.max_yil)

        def tamam(e):
            f.siralama, f.sayfa, f.min_puan = siralama.value, sayfa.value, int(puan.value)
            f.min_yil = int(ilk.value) if ilk.value else None
            f.max_yil = int(son.value) if son.value else None
            page.pop_dialog()
            self._yerel_goster()
            page.update()

        def temizle(e):
            page.pop_dialog()
            self._temizle()

        page.show_dialog(ft.AlertDialog(
            title="Filtrele ve sırala", scrollable=True,
            content=ft.Column([ft.Row([siralama]), ft.Row([sayfa]), ft.Row([puan]), ft.Row([ilk, son])],
                              tight=True, spacing=16, width=360),
            actions=[ft.TextButton("Temizle", on_click=temizle), ft.FilledButton("Uygula", on_click=tamam)],
        ))
