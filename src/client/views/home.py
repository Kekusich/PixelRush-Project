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


CARD_W = 210
CARD_H = 260

@ft.component
def ModeCard(title: str, subtitle: str, icon_src: str, on_click):
    tilt, set_tilt = ft.use_state((0.0, 0.0, False))  # (nx, ny, hovered)
    nx, ny, hovered = tilt

    def handle_hover(e: ft.HoverEvent):
        if e.local_position is None:
            return
        dx = max(-1.0, min(1.0, (e.local_position.x - CARD_W / 2) / (CARD_W / 2)))
        dy = max(-1.0, min(1.0, (e.local_position.y - CARD_H / 2) / (CARD_H / 2)))
        set_tilt((dx, dy, True))

    def handle_exit(_):
        set_tilt((0.0, 0.0, False))

    matrix = ft.Matrix4.identity()
    if hovered:
        matrix.set_entry(3, 2, 0.0018)  # 3D-перспектива
        matrix.rotate_x(-ny * 0.22)     # наклон вверх/вниз по оси X
        matrix.rotate_y(nx * 0.22)      # наклон влево/вправо по оси Y

    card = ft.Container(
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
                    height=135,
                    alignment=ft.Alignment.CENTER,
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
        width=CARD_W,
        height=CARD_H,
        bgcolor=COLOR_SURFACE,
        border_radius=16,
        border=ft.Border.all(
            2 if hovered else 1,
            ft.Colors.with_opacity(0.3 if hovered else 0.08, COLOR_DARK),
        ),
        padding=ft.Padding.all(20),
        scale=1.04 if hovered else 1.0,
        transform=ft.Transform(matrix=matrix, alignment=ft.Alignment.CENTER),
        animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
        shadow=ft.BoxShadow(
            blur_radius=28 if hovered else 20,
            spread_radius=2 if hovered else 0,
            color=ft.Colors.with_opacity(0.2 if hovered else 0.1, ft.Colors.BLACK),
            offset=ft.Offset(-nx * 10, (14 if hovered else 10) - ny * 10),
        ),
    )

    return ft.GestureDetector(
        content=card,
        mouse_cursor=ft.MouseCursor.CLICK,
        on_hover=handle_hover,
        on_exit=handle_exit,
        on_tap=on_click,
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
                    ModeCard(
                        title="Холст",
                        subtitle="Совместное\nрисование на холсте",
                        icon_src="icons/canvas_icon.png",
                        on_click=lambda _: page.navigate("/canvas"),
                    ),
                    ModeCard(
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