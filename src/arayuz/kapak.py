"""Kitap kapakları: varsa gerçek kapak, yoksa kitaba özgü çizilmiş kapak."""

import zlib

import flet as ft

from kitap.model import Kitap

# (zemin, desen, yazı)
PALETLER = [
    ("#E94560", "#F7A072", "#FFFFFF"), ("#0F5C6E", "#F2C14E", "#FFFFFF"),
    ("#F1E3C6", "#C8553D", "#2B2118"), ("#2F4B8F", "#8FC1E3", "#FFFFFF"),
    ("#2E6B4F", "#B7D66B", "#FFFFFF"), ("#4B2E6F", "#E08DAC", "#FFFFFF"),
    ("#DDE5EC", "#3D5A80", "#16213E"), ("#8A3324", "#EBB55F", "#FFFFFF"),
]


def _ozet(k: Kitap) -> int:
    return zlib.crc32(k.baslik.encode())


def palet(k: Kitap) -> tuple[str, str, str]:
    return PALETLER[_ozet(k) % len(PALETLER)]


def _desen(no: int, g: float, y: float, renk: str) -> list[ft.Control]:
    """Kapağın alt yarısını dolduran geometrik desen."""
    def sekil(sol, ust, en, boy, koseler=0, saydam=1.0, aci=0.0):
        return ft.Container(left=sol, top=ust, width=en, height=boy, bgcolor=renk, opacity=saydam,
                            border_radius=koseler, rotate=aci)
    if no == 0:  # doğan güneş
        return [sekil(g * 0.12, y * 0.62, g * 0.9, g * 0.9, g, 0.45),
                sekil(g * 0.27, y * 0.72, g * 0.6, g * 0.6, g)]
    if no == 1:  # şeritler
        return [sekil(0, y * (0.56 + i * 0.09), g, y * 0.045, 0, 1 - i * 0.17) for i in range(5)]
    if no == 2:  # kemerler
        kose = ft.BorderRadius.only(top_left=g, top_right=g)
        return [sekil(g * 0.16, y * 0.52, g * 0.76, y * 0.5, kose, 0.4),
                sekil(g * 0.32, y * 0.64, g * 0.44, y * 0.4, kose)]
    if no == 3:  # tepeler
        return [sekil(g * 0.35, y * 0.62, g * 0.8, g * 0.8, 0, 0.45, 0.785),
                sekil(-g * 0.05, y * 0.74, g * 0.7, g * 0.7, 0, 1, 0.785)]
    # merdiven
    return [sekil(g * (0.08 + i * 0.23), y * (0.82 - i * 0.09), g * 0.23, y, 0, 0.4 + i * 0.2) for i in range(4)]


def _ciz(k: Kitap, g: float) -> ft.Control:
    y = g * 1.5
    zemin, renk, yazi = palet(k)
    bosluk = g * 0.13
    en_uzun = max(len(s) for s in k.baslik.split())
    boyut = max(7, min(g / 6.6, (g - bosluk * 1.7) / (en_uzun * 0.7)))
    return ft.Container(
        width=g, height=y, bgcolor=zemin, border_radius=max(3, g * 0.03),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Stack([
            *_desen(_ozet(k) // 8 % 5, g, y, renk),
            ft.Container(left=0, top=0, width=g * 0.045, height=y, bgcolor="#000000", opacity=0.18),
            ft.Container(
                left=bosluk, top=g * 0.1, width=g - bosluk * 1.6,
                content=ft.Column([
                    ft.Text(k.baslik, color=yazi, size=boyut, font_family="Baslik", max_lines=4,
                            style=ft.TextStyle(height=1.15), overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(k.yazar, color=yazi, size=max(6, g / 14), opacity=0.85, max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS, visible=g >= 90),
                ], spacing=g * 0.03, tight=True)),
        ]),
    )


def kapak(k: Kitap, genislik: float = 64, golge: bool = False) -> ft.Control:
    icerik = _ciz(k, genislik)
    if k.kapak:
        icerik = ft.Image(
            src=k.kapak, width=genislik, height=genislik * 1.5, fit=ft.BoxFit.COVER,
            border_radius=max(3, genislik * 0.03), error_content=icerik,
            semantics_label=f"{k.baslik} kapağı")
    if not golge:
        return icerik
    return ft.Container(icerik, width=genislik, height=genislik * 1.5, shadow=ft.BoxShadow(
        blur_radius=24, color=ft.Colors.with_opacity(0.4, "#000000"), offset=ft.Offset(0, 10)))
