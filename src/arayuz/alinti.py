"""Alıntı kartı ve ekleme/düzenleme penceresi."""

import flet as ft

from .parcalar import soluk


def alinti_karti(uyg, k, a: dict, bitti=None, kaynak: bool = False) -> ft.Control:
    """`kaynak`: kitabın adını da yazar ve dokununca kitabı açar."""
    async def kopyala(e):
        sayfa = f", s. {a['sayfa']}" if a["sayfa"] else ""
        await ft.Clipboard().set(f"“{a['metin']}”\n{k.yazar}, {k.baslik}{sayfa}")
        uyg.bildir("Alıntı kopyalandı.")

    alt = [f"{k.baslik}, {k.yazar}"] if kaynak else []
    if a["sayfa"]:
        alt.append(f"sayfa {a['sayfa']}")
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=12,
        padding=ft.Padding.only(left=16, top=14, right=6, bottom=6),
        on_click=(lambda e: uyg.detay_ac(k.id)) if kaynak else None,
        content=ft.Column([
            ft.Container(ft.Text(f"“{a['metin']}”", size=16, font_family="Baslik"), padding=ft.Padding.only(right=10)),
            ft.Row([
                soluk(", ".join(alt), 13, expand=True),
                ft.IconButton(ft.Icons.CONTENT_COPY, icon_size=18, tooltip="Kopyala", on_click=kopyala),
                ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_size=18, tooltip="Düzenle ya da sil", visible=not kaynak,
                              on_click=lambda e: alinti_penceresi(uyg, k, a, bitti)),
            ], spacing=0)], spacing=2, tight=True))


def alinti_penceresi(uyg, k, mevcut: dict | None, bitti):
    metin = ft.TextField(label="Alıntı", value=mevcut["metin"] if mevcut else "", multiline=True, min_lines=3,
                         max_lines=8, max_length=2000, counter="", autofocus=True)
    sayfa = ft.TextField(label="Sayfa (isteğe bağlı)", value=str(mevcut["sayfa"] or "") if mevcut else "",
                         keyboard_type=ft.KeyboardType.NUMBER, max_length=5, counter="",
                         input_filter=ft.NumbersOnlyInputFilter())
    digerleri = [a for a in k.alintilar if a is not mevcut]

    def yaz(liste, mesaj):
        uyg.depo.alintilari_yaz(uyg.kimlik, k.id, liste)
        uyg.page.pop_dialog()
        bitti()
        uyg.bildir(mesaj)

    def kaydet(e):
        if not metin.value.strip():
            metin.error = "Alıntıyı yaz."
            return metin.update()
        yeni = {"metin": metin.value, "sayfa": int(sayfa.value) if sayfa.value else None}
        yaz([yeni if a is mevcut else a for a in k.alintilar] if mevcut else [*k.alintilar, yeni],
            "Alıntı kaydedildi.")

    uyg.page.show_dialog(ft.AlertDialog(
        title="Alıntıyı düzenle" if mevcut else "Alıntı ekle", scrollable=True,
        content=ft.Column([metin, sayfa], tight=True, spacing=14, width=380),
        actions=[ft.TextButton("Sil", visible=bool(mevcut), on_click=lambda e: yaz(digerleri, "Alıntı silindi.")),
                 ft.TextButton("Vazgeç", on_click=lambda e: uyg.page.pop_dialog()),
                 ft.FilledButton("Kaydet", on_click=kaydet)]))
