import flet as ft

from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    COLOR_SURFACE,
    PAGE_GRADIENT,
    header,
    nav_button,
    text_button,
)


def mode_card(title: str, subtitle: str, icon_src: str, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Image(
                        src=icon_src,
                        width=128,
                        height=128,
                        fit=ft.BoxFit.CONTAIN,
                    ),
                    width=170,
                    alignment=ft.Alignment.CENTER,
                    expand=True,
                ),
                ft.Text(
                    title,
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=COLOR_DARK,
                ),
                ft.Text(
                    subtitle,
                    size=13,
                    color=COLOR_LIGHT_DARK,
                ),
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        width=210,
        height=260,
        bgcolor=COLOR_SURFACE,
        border_radius=16,
        padding=ft.Padding.all(20),
        on_click=on_click,
        ink=True,
        shadow=ft.BoxShadow(
            blur_radius=20,
            color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
            offset=ft.Offset(0, 10),
        ),
    )


@ft.component
def HomeView():
    page = ft.context.page
    api = get_api()

    async def handle_logout(e=None):
        try:
            await api.logout()
        finally:
            page.navigate("/auth/login")

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            right_controls=[
                nav_button(
                    "Профиль",
                    icon=ft.Icons.PERSON_OUTLINE,
                    on_click=lambda _: page.navigate("/profile"),
                ),
                nav_button(
                    "Кланы",
                    icon=ft.Icons.SHIELD_OUTLINED,
                    on_click=lambda _: page.navigate("/clans"),
                ),
                text_button("Выйти", on_click=handle_logout),
            ],
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    center_content = ft.Column(
        [
            ft.Text(
                "Чем займёмся?",
                size=32,
                weight=ft.FontWeight.BOLD,
                color=COLOR_DARK,
            ),
            ft.Text(
                "Выбери, куда хочешь отправиться.",
                size=14,
                color=COLOR_LIGHT_DARK,
            ),
            ft.Container(height=24),
            ft.Row(
                [
                    mode_card(
                        title="Холст",
                        subtitle="Совместное\nрисование на холсте",
                        icon_src="icons/canvas_icon.png",
                        on_click=lambda _: page.navigate("/canvas"),
                    ),
                    mode_card(
                        title="Мини-игры",
                        subtitle="Быстрые командные\nигры",
                        icon_src="icons/minigames_icon.png",
                        on_click=lambda _: page.navigate("/minigames"),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=20,
                wrap=True,
            ),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        alignment=ft.MainAxisAlignment.CENTER,
        expand=True,
    )

    return ft.View(
        route="/",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [top_bar],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        center_content,
                        ft.Container(height=60),
                    ],
                    expand=True,
                ),
                gradient=PAGE_GRADIENT,
                expand=True,
            )
        ],
    )