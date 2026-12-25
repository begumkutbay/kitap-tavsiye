"""Renk temaları. Yeni tema eklemek için TEMALAR'a bir satır yetmesi hedeflenir."""

from dataclasses import dataclass

import flet as ft

GENIS = 760  # bu genişlikten sonra alt menü yerine yan menü


@dataclass(frozen=True)
class Ton:
    zemin: str      # sayfa
    menu: str       # menü çubuğu
    kart: str
    yuksek: str     # pencere, ilerleme çubuğu zemini
    metin: str
    soluk: str
    ana: str        # düğme ve vurgu
    ana_ustu: str
    ikinci: str     # durum yazıları, ilerleme
    secili: str     # seçili menü ve etiket
    bant: str       # karşılama alanı
    bant_ustu: str


@dataclass(frozen=True)
class Tema:
    ad: str
    acik: Ton
    koyu: Ton


TEMALAR = {
    "gece": Tema(
        "Gece",
        Ton("#F6F6FC", "#FFFFFF", "#FFFFFF", "#E4E4F1", "#1A1A2E", "#565872", "#B3274A", "#FFFFFF",
            "#00705A", "#DDE3FF", "#26305E", "#FFFFFF"),
        Ton("#1A1A2E", "#151527", "#23243F", "#333759", "#F1F0F7", "#B9BACD", "#FF7D92", "#3A0713",
            "#5FD6B8", "#34467C", "#E94560", "#FFFFFF")),
    "bal": Tema(
        "Bal",
        Ton("#FFFFFF", "#FFF6DC", "#FFF6DC", "#F6E3AE", "#2B1D0E", "#6E5B45", "#8A4B00", "#FFFFFF",
            "#37693D", "#FFDC7A", "#FFC02E", "#2B1D0E"),
        Ton("#21160D", "#1A110A", "#33241A", "#4B3626", "#FFF3DC", "#D2BDA2", "#FFC02E", "#2B1D0E",
            "#A8D08D", "#6B4A17", "#FFC02E", "#2B1D0E")),
    "orman": Tema(
        "Orman",
        Ton("#F4F8F4", "#FFFFFF", "#FFFFFF", "#DCE8DD", "#10261C", "#4C6357", "#0B6B45", "#FFFFFF",
            "#A2431F", "#C6EBCF", "#0F4D35", "#FFFFFF"),
        Ton("#0E1F18", "#0A1812", "#183027", "#28473A", "#ECF5EE", "#AAC4B5", "#7ADDA3", "#00391F",
            "#FFB38A", "#25533F", "#1F7A54", "#FFFFFF")),
    "gokyuzu": Tema(
        "Gökyüzü",
        Ton("#F3F7FF", "#FFFFFF", "#FFFFFF", "#DBE6FA", "#0D1B3E", "#4D5B7C", "#1D4ED8", "#FFFFFF",
            "#B4236B", "#CFE0FF", "#1D4ED8", "#FFFFFF"),
        Ton("#0D1630", "#091024", "#182448", "#2A3A69", "#EEF3FF", "#AEBBDA", "#8DB4FF", "#06225F",
            "#FF9EC7", "#2B4687", "#2B5CE6", "#FFFFFF")),
}


def _sema(t: Ton) -> ft.ColorScheme:
    return ft.ColorScheme(
        primary=t.ana, on_primary=t.ana_ustu, primary_container=t.bant, on_primary_container=t.bant_ustu,
        secondary=t.ikinci, on_secondary=t.zemin, secondary_container=t.secili, on_secondary_container=t.metin,
        surface=t.zemin, on_surface=t.metin, on_surface_variant=t.soluk,
        surface_container_lowest=t.menu, surface_container_low=t.kart, surface_container=t.kart,
        surface_container_high=t.yuksek, surface_container_highest=t.yuksek,
        outline=t.soluk, outline_variant=t.yuksek, error="#BA1A1A" if t.metin < "#8" else "#FFB4AB",
    )


def uygula(page: ft.Page, ad: str = "gece"):
    tema = TEMALAR.get(ad, TEMALAR["gece"])
    page.fonts = {
        "Metin": "fonts/SourceSans3-Regular.ttf",
        "MetinKalin": "fonts/SourceSans3-SemiBold.ttf",
        "Baslik": "fonts/Literata-SemiBold.ttf",
    }
    page.theme = ft.Theme(color_scheme=_sema(tema.acik), scaffold_bgcolor=tema.acik.zemin, font_family="Metin")
    page.dark_theme = ft.Theme(color_scheme=_sema(tema.koyu), scaffold_bgcolor=tema.koyu.zemin, font_family="Metin")
