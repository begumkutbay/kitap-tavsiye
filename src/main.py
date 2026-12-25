import flet as ft

from arayuz.uygulama import Uygulama
from kitap import tarayici
from kitap.depo import Depo

ortak_depo: Depo | None = None


async def main(page: ft.Page):
    global ortak_depo
    if page.pyodide:  # GitHub Pages'teki sunucusuz web sürümü
        tercihler = ft.SharedPreferences()
        depo = await tarayici.ac(tercihler)
        Uygulama(page, depo)
        page.run_task(tarayici.izle, depo, tercihler)
        return
    if ortak_depo is None:
        ortak_depo = Depo()
    Uygulama(page, ortak_depo)


if __name__ == "__main__":
    ft.run(main)
