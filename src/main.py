import flet as ft

from arayuz.uygulama import Uygulama
from kitap.depo import Depo

depo = Depo()


def main(page: ft.Page):
    Uygulama(page, depo)


if __name__ == "__main__":
    ft.run(main)
