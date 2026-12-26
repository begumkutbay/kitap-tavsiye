"""Birden çok ekranda kullanılan küçük parçalar."""

import re

import flet as ft

from kitap.model import OKUMA_DURUMLARI, Kitap

from .kapak import kapak

SOLUK = ft.Colors.ON_SURFACE_VARIANT


def baslik(metin: str, boyut: int = 26, **ek) -> ft.Text:
    return ft.Text(metin, size=boyut, font_family="Baslik", **ek)


def soluk(metin: str, boyut: int = 14, **ek) -> ft.Text:
    return ft.Text(metin, size=boyut, color=SOLUK, **ek)


def eposta_gecerli(metin: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", metin.strip()))


def durum_metni(k: Kitap) -> str:
    durum = []
    if k.okuma == "okuyorum" and k.ilerleme:
        durum.append(f"%{round(k.ilerleme)} okundu")
    elif k.okuma:
        durum.append(OKUMA_DURUMLARI[k.okuma])
    if k.puan:
        durum.append(f"puanım {k.puan}")
    return ", ".join(durum)


def kitap_karosu(k: Kitap, genislik: float, tikla, favori_tikla=None, eylem=None) -> ft.Control:
    """Kapağı öne çıkaran dikey kart. Kalp, kapağın köşesinde durur."""
    kose = eylem
    if favori_tikla:
        kose = ft.IconButton(
            icon=ft.Icons.FAVORITE if k.favori else ft.Icons.FAVORITE_BORDER, icon_size=18,
            icon_color="#FF7D92" if k.favori else "#FFFFFF", bgcolor="#99151527",
            width=36, height=36, padding=0, on_click=favori_tikla,
            tooltip="Favorilerden çıkar" if k.favori else "Favorilere ekle")
    resim = ft.Container(
        ft.Stack([kapak(k, genislik)] + ([ft.Container(kose, right=5, bottom=5)] if kose else [])),
        width=genislik, height=genislik * 1.5, on_click=tikla, animate_scale=140, scale=1)

    def ustunde(e):
        resim.scale = 1.03 if e.data in (True, "true") else 1
        resim.update()

    resim.on_hover = ustunde
    alt = durum_metni(k)
    return ft.Container(
        width=genislik,
        content=ft.Column([
            resim,
            ft.Text(k.baslik, size=14, font_family="MetinKalin", max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS),
            ft.Text(alt or k.yazar, size=13, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS,
                    color=ft.Colors.SECONDARY if alt else SOLUK),
        ], spacing=3, tight=True))


def izgara(karolar: list[ft.Control]) -> ft.Control:
    return ft.Row(karolar, wrap=True, spacing=14, run_spacing=20,
                  vertical_alignment=ft.CrossAxisAlignment.START)


def raf(ad: str, karolar: list[ft.Control], sagda: ft.Control | None = None) -> ft.Control:
    return ft.Column([
        ft.Row([baslik(ad, 19, expand=True, max_lines=2)] + ([sagda] if sagda else [])),
        ft.Row(karolar, spacing=14, scroll=ft.ScrollMode.HIDDEN,
               vertical_alignment=ft.CrossAxisAlignment.START),
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def bos_durum(ikon, ana: str, aciklama: str, eylem: ft.Control | None = None) -> ft.Control:
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=48, horizontal=16),
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            [ft.Icon(ikon, size=40, color=SOLUK),
             ft.Text(ana, size=18, font_family="MetinKalin", text_align=ft.TextAlign.CENTER),
             soluk(aciklama, text_align=ft.TextAlign.CENTER)] + ([eylem] if eylem else []),
            horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10,
        ),
    )
