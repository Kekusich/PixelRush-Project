import flet as ft

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"
INPUT_BG = "#FFF3E9"


def create_profile_edit(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(
                    "PixelRush",
                    size=30,
                    weight=ft.FontWeight.W_800,
                    color=DARK,
                ),
            ],
            alignment=ft.MainAxisAlignment.START,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        width=960,
    )

    avatar_preview = ft.Container(
        content=ft.Text(
            "Нет аватара",
            size=12,
            color="#AD4161",
            text_align=ft.TextAlign.CENTER,
        ),
        width=96,
        height=96,
        bgcolor=INPUT_BG,
        border_radius=48,
        alignment=ft.Alignment.CENTER,
    )

    name_input = ft.TextField(
        value="Игрок 1",
        bgcolor="transparent",
        border=ft.InputBorder.NONE,
        content_padding=ft.Padding(left=14, right=14, top=10, bottom=10),
        text_size=14,
        color=DARK,
        expand=True,
    )

    name_field_block = ft.Column(
        controls=[
            ft.Text(
                "Имя профиля",
                size=13,
                weight=ft.FontWeight.W_600,
                color=DARK,
            ),
            ft.Container(
                content=ft.Row(
                    controls=[name_input],
                    expand=True,
                ),
                bgcolor=INPUT_BG,
                border_radius=6,
                height=42,
                expand=True,
            ),
        ],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    card = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        avatar_preview,
                        ft.Column(
                            controls=[
                                ft.Button(
                                    "Загрузить аватар профиля",
                                    bgcolor=DARK,
                                    color="white",
                                    height=38,
                                    style=ft.ButtonStyle(
                                        shape=ft.RoundedRectangleBorder(radius=6),
                                        padding=ft.Padding(
                                            left=18, right=18, top=0, bottom=0
                                        ),
                                        text_style=ft.TextStyle(
                                            size=13,
                                            weight=ft.FontWeight.W_600,
                                        ),
                                    ),
                                    on_click=lambda e: None,
                                ),
                                ft.Text(
                                    "PNG или JPG, до 2 МБ",
                                    size=11,
                                    color=TEXT_SECONDARY,
                                ),
                            ],
                            spacing=8,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=24,
                ),
                name_field_block,
                ft.Row(
                    controls=[
                        ft.Button(
                            "Сохранить",
                            bgcolor=DARK,
                            color="white",
                            width=116,
                            height=38,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=6),
                                padding=0,
                                text_style=ft.TextStyle(
                                    size=13,
                                    weight=ft.FontWeight.W_600,
                                ),
                            ),
                            on_click=lambda e: navigate("/profile"),
                        ),
                        ft.TextButton(
                            "Отмена",
                            style=ft.ButtonStyle(
                                color=TEXT_SECONDARY,
                                text_style=ft.TextStyle(size=13),
                            ),
                            on_click=lambda e: navigate("/profile"),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=14,
                ),
            ],
            spacing=24,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        padding=ft.Padding(left=32, right=32, top=28, bottom=28),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        width=540,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#40562747",
            offset=ft.Offset(0, 8),
        ),
    )

    body = ft.Column(
        controls=[
            ft.Text(
                "Редактирование профиля",
                size=34,
                weight=ft.FontWeight.W_900,
                color=DARK,
                text_align=ft.TextAlign.CENTER,
            ),
            card,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=24,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                header,
                ft.Container(
                    content=body,
                    alignment=ft.Alignment.CENTER,
                    expand=True,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=24,
            expand=True,
        ),
        padding=ft.Padding(left=32, right=32, top=28, bottom=32),
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#FFC59E", "#FF9F9A", "#E66277"],
            stops=[0.0, 0.4, 1.0],
        ),
    )