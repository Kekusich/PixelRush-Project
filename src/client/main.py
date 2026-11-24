import flet as ft

from client.api_client import ApiClient


def main(page: ft.Page):
    page.title = "PixelRush"
    page.theme_mode = ft.ThemeMode.DARK

    api = ApiClient()


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8100)