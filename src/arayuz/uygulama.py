"""Ekranları, menüyü ve oturumu bir arada tutan ana sınıf."""

import asyncio

import flet as ft

from kitap import bulut, internet
from kitap.ag import AgHatasi, Istemci
from kitap.depo import Depo, KayitHatasi
from kitap.model import Kitap

from . import ekranlar, tema
from .anasayfa import ana_sayfa
from .detay import detay_gorunumu
from .giris import giris_ekrani
from .kesfet import Kesfet
from .parcalar import kitap_karosu

SEKMELER = [
    ("Ana sayfa", ft.Icons.AUTO_STORIES_OUTLINED, ft.Icons.AUTO_STORIES),
    ("Keşfet", ft.Icons.SEARCH, ft.Icons.SEARCH),
    ("Listem", ft.Icons.BOOKMARK_BORDER, ft.Icons.BOOKMARK),
    ("Hesap", ft.Icons.PERSON_OUTLINE, ft.Icons.PERSON),
]


class Uygulama:
    def __init__(self, page: ft.Page, depo: Depo):
        self.page, self.depo = page, depo
        self.tek_kisilik = page.pyodide
        # Tarayıcıda aynı sunucuyu birden çok kişi kullanabilir; orada oturum hatırlanmaz.
        self.hatirla = self.tek_kisilik or not page.web
        self.kimlik: int | None = None
        self.bulut: bulut.Bulut | None = None
        self.esitleme = ""  # Hesap sayfasında gösterilen durum
        self.esit_kilit = asyncio.Lock()
        self.ilk_acilis = True
        self.yerel_hesap: int | None = None
        self.sekme = 0
        self.son_en = page.width
        page.title = "Kitap Tavsiye"
        page.padding = 0
        page.locale_configuration = ft.LocaleConfiguration(  # takvim ve kopyala/yapıştır menüsü
            supported_locales=[ft.Locale("tr", "TR")], current_locale=ft.Locale("tr", "TR"))
        tema.uygula(page)
        page.on_view_pop = lambda e: self.geri()
        page.on_app_lifecycle_state_change = self._uygulama_durumu
        page.on_resize = lambda e: self._boyut_degisti()

        kayitli = depo.oturum() if self.hatirla else None
        k = depo.kullanici(kayitli) if kayitli else None
        if k and bulut.acik() and not k["bulut_id"]:
            self.yerel_hesap = kayitli  # üyelikten önceki liste; formda hesaba taşınır
            self._giris_goster()
        elif k:
            if k["bulut_id"] and bulut.acik():
                self.bulut = bulut.Bulut(k["jeton"], lambda j: depo.jeton_kaydet(kayitli, j))
            self.oturum_ac(kayitli)
        else:
            self._giris_goster()

    # --- oturum -----------------------------------------------------------
    def oturum_ac(self, kimlik: int):
        self.kimlik, self.sekme = kimlik, 0
        if self.hatirla:
            self.depo.oturum_kaydet(kimlik)
        self._tema_uygula()
        self.kesfet, self.listem = Kesfet(self), ekranlar.Listem(self)
        self.alan = ft.Container(padding=20)
        self.kaydirma = ft.Column([self.alan], scroll=ft.ScrollMode.AUTO, expand=True,
                                  horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.yan = ft.NavigationRail(
            destinations=[ft.NavigationRailDestination(icon=i, selected_icon=s, label=a) for a, i, s in SEKMELER],
            label_type=ft.NavigationRailLabelType.ALL, min_width=96, bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            on_change=lambda e: self.sekme_ac(e.control.selected_index))
        self.alt = ft.NavigationBar(
            destinations=[ft.NavigationBarDestination(icon=i, selected_icon=s, label=a) for a, i, s in SEKMELER],
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOWEST,
            on_change=lambda e: self.sekme_ac(e.control.selected_index))
        kok = self.page.views[0]
        kok.controls = [ft.SafeArea(ft.Row([self.yan, self.kaydirma], spacing=0, expand=True,
                                           vertical_alignment=ft.CrossAxisAlignment.STRETCH), expand=True)]
        kok.vertical_alignment = ft.MainAxisAlignment.START
        kok.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        kok.scroll = None
        kok.navigation_bar = self.alt
        self._menu_yerlestir()
        self.yenile()
        self.page.run_task(self._kapaklari_getir)
        if self.bulut:
            self.page.run_task(self._esitleme_dongusu, self.bulut)

    async def bulutla_ac(self, oturum: bulut.Bulut, yerel: int | None):
        """Üyelik ya da giriş başarılı: listeyi indir, istenirse cihazdakini ekle."""
        kimlik = self.depo.bulut_hesabi(oturum.kimlik, oturum.ad, oturum.eposta)
        gelen = await oturum.cek()
        if gelen:
            self.depo.birlestir(kimlik, gelen)
        if yerel:
            self.depo.birlestir(kimlik, self.depo.disari(yerel))
        await oturum.yaz(self.depo.disari(kimlik))
        if yerel:
            self.depo.kullanici_sil(yerel)  # listesi artık hesapta
        self.yerel_hesap = None
        if self.hatirla:
            self.depo.jeton_kaydet(kimlik, oturum.yenileme)
            oturum.jeton_degisti = lambda j: self.depo.jeton_kaydet(kimlik, j)
        self.bulut, self.esitleme = oturum, "Listelerin hesabında güncel."
        self.oturum_ac(kimlik)

    # --- eşitleme ---------------------------------------------------------
    async def _esitle(self, oturum: bulut.Bulut):
        async with self.esit_kilit:
            if oturum is not self.bulut:
                return
            kimlik = self.kimlik
            gelen = await oturum.cek()
            degisti = bool(gelen) and self.depo.birlestir(kimlik, gelen)
            giden = self.depo.disari(kimlik)
            if giden != gelen:
                await oturum.yaz(giden)
            if degisti and self.kimlik == kimlik and len(self.page.views) == 1:
                self._tema_uygula()
                self.yenile()

    async def _esitleme_dongusu(self, oturum: bulut.Bulut):
        """Açılışta ve her değişiklikten kısa süre sonra eşitler; bağlantı yoksa bekler."""
        son, bekle = -1, 0.0
        while oturum is self.bulut:
            if self.depo.surum != son:
                surum = self.depo.surum
                try:
                    await self._esitle(oturum)
                    son, bekle, yeni = surum, 1.0, "Listelerin hesabında güncel."
                except bulut.OturumBitti:
                    self.esitleme = "Oturumun sona erdi. Çıkış yapıp yeniden giriş yap, listen korunur."
                    self.bildir(self.esitleme)
                    return
                except KayitHatasi:
                    bekle, yeni = 20.0, "Sunucuya ulaşılamıyor. Değişikliklerin bağlanınca hesabına işlenecek."
                if yeni != self.esitleme and oturum is self.bulut:
                    self.esitleme = yeni
                    if self.sekme == 3 and len(self.page.views) == 1:
                        self.yenile()
            await asyncio.sleep(bekle or 1.0)

    async def _uygulama_durumu(self, e):
        if e.state == ft.AppLifecycleState.RESUME and self.bulut:
            try:
                await self._esitle(self.bulut)
            except (KayitHatasi, bulut.OturumBitti):
                pass  # durum yazısını eşitleme döngüsü günceller

    async def cikis_yap(self):
        """Son değişiklikleri gönderir, sonra listeyi bu cihazdan kaldırır."""
        oturum, kimlik = self.bulut, self.kimlik
        if oturum:
            try:
                await self._esitle(oturum)
                self.bulut = None
                await oturum.cikis()
            except (KayitHatasi, bulut.OturumBitti):
                # Gönderilemeyen değişiklik kaybolmasın: liste cihazda kalır, girişte birleşir.
                if self.bulut:
                    self.bulut = None
                    self.depo.jeton_kaydet(kimlik, "")
                    return self.oturum_kapat()
            self.depo.kullanici_sil(kimlik)
        self.oturum_kapat()

    async def hesabi_sil(self):
        oturum, kimlik = self.bulut, self.kimlik
        await oturum.hesap_sil()
        self.bulut = None
        self.depo.kullanici_sil(kimlik)
        self.oturum_kapat()

    def oturum_kapat(self):
        self.kimlik, self.ilk_acilis = None, False
        if self.hatirla:
            self.depo.oturum_kaydet(None)
        self._giris_goster()

    def _giris_goster(self):
        tema.uygula(self.page)
        self.page.theme_mode = ft.ThemeMode.DARK
        self.giris_genis = self.genis
        kok = self.page.views[0]
        kok.navigation_bar = None
        kok.vertical_alignment = ft.MainAxisAlignment.CENTER
        kok.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        kok.scroll = ft.ScrollMode.AUTO  # klavye açılınca form kaydırılabilsin
        kok.controls = [ft.SafeArea(giris_ekrani(self))]
        self.page.update()

    def _tema_uygula(self):
        k = self.depo.kullanici(self.kimlik)
        tema.uygula(self.page, k["tema"])
        self.page.theme_mode = ft.ThemeMode.DARK if k["koyu_tema"] else ft.ThemeMode.LIGHT

    def tema_degistir(self, ad: str | None = None, koyu: bool | None = None):
        k = self.depo.kullanici(self.kimlik)
        self.depo.tema_kaydet(self.kimlik, ad or k["tema"], bool(k["koyu_tema"]) if koyu is None else koyu)
        self._tema_uygula()
        self.yenile()

    @property
    def genis(self) -> bool:
        return (self.page.width or 0) >= tema.GENIS

    @property
    def karo_eni(self) -> float:
        """Telefonda yan yana üç kapak; geniş ekranda sabit boy."""
        return 146 if self.genis else int(((self.page.width or 390) - 40 - 28) / 3)

    # --- gezinme ----------------------------------------------------------
    def _menu_yerlestir(self):
        self.yan.visible, self.alt.visible = self.genis, not self.genis
        self.alan.padding = ft.Padding.symmetric(vertical=28, horizontal=36) if self.genis else 20

    def _boyut_degisti(self):
        if self.page.width == self.son_en:
            return  # yalnızca yükseklik değişti (ör. telefonda klavye açıldı)
        self.son_en = self.page.width
        if self.kimlik:
            self._menu_yerlestir()
            self.yenile()
        elif self.giris_genis != self.genis:
            self._giris_goster()

    def sekme_ac(self, sira: int):
        self.sekme = sira
        self.yenile()

    def kategori_ac(self, kategori: str):
        self.kesfet.kategori_ayarla(kategori)
        self.sekme_ac(1)

    def yenile(self):
        self.yan.selected_index = self.alt.selected_index = self.sekme
        self.alan.content = [
            lambda: ana_sayfa(self), self.kesfet.ciz, self.listem.ciz, lambda: ekranlar.hesap(self),
        ][self.sekme]()
        self.page.update()

    def detay_ac(self, kitap_id: int):
        self.sayfa_ac(detay_gorunumu(self, kitap_id))

    def sayfa_ac(self, gorunum: ft.View):
        self.page.views.append(gorunum)
        self.page.update()

    def geri(self):
        if len(self.page.views) > 1:
            kaydet = self.page.views.pop().data
            if kaydet:
                kaydet()  # yazılmakta olan not kaybolmasın
            self.yenile()

    # --- ekranların ortak kullandıkları ---------------------------------------
    def kitaplar(self) -> list[Kitap]:
        return self.depo.kitaplar(self.kimlik)

    def bildir(self, metin: str):
        self.page.show_dialog(ft.SnackBar(metin))

    def karo(self, k: Kitap, genislik: float | None = None) -> ft.Control:
        def favori(e):
            self.depo.favori_yap(self.kimlik, k.id, not k.favori)
            self.yenile()

        return kitap_karosu(k, genislik or self.karo_eni, lambda e: self.detay_ac(k.id), favori)

    def raf_karolari(self, kitaplar: list[Kitap]) -> list[ft.Control]:
        """Geniş ekranda sığan kadar karo; telefonda yana kaydırılır."""
        if self.genis:
            kitaplar = kitaplar[:max(3, int((self.page.width - 96 - 72 + 14) // (self.karo_eni + 14)))]
        return [self.karo(k, None if self.genis else 124) for k in kitaplar]

    async def _kapaklari_getir(self):
        """Katalog kapaklarını arka planda, her kitap için bir kez arar."""
        eksik = self.depo.kapaksizlar()
        bulunan = hata = 0
        async with Istemci() as istemci:
            for k in eksik:
                try:
                    url = await internet.kapak_bul(k, istemci)
                except (AgHatasi, ValueError):
                    hata += 1
                    if hata == 5:
                        break  # bağlantı yok ya da servis yoğun; sonraki açılışta sürer
                    continue
                self.depo.kapak_kaydet(k.id, url)
                bulunan += bool(url)
                await asyncio.sleep(0.4)
        if bulunan and self.kimlik and len(self.page.views) == 1 and self.sekme == 0:
            self.yenile()
