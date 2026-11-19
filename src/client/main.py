import flet as ft

from client.api_client import ApiClient


def main(page: ft.Page):
    page.title = "PixelRush"
    page.theme_mode = ft.ThemeMode.DARK

    api = ApiClient()

    status = ft.Text("...", size=16)

    async def ping_api(e) -> None:
        try:
            data = await api.get("/health")
            status.value = f"API: {data}"
        except Exception as exc:
            status.value = f"API недоступен: {exc}"
        page.update()

    page.add(
        ft.Text("PixelRush ЕРМАКОВ ПРИВЕТ", size=30),
        ft.Button("Ping API", on_click=ping_api),
        status,
    )


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8100)