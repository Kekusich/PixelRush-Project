import flet as ft

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_TEXT = "#8F3858"
CARD_BACKGROUND = "#FFC59E"


def create_home_page(page: ft.Page):
    """Создаёт главную страницу PixelRush."""

    def navigate(route: str):
        page.navigate(route)

    def nav_button(icon, text, route):
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(icon, color="white", size=21),
                    ft.Text(
                        text,
                        color="white",
                        size=16,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
                spacing=6,
                tight=True,
            ),
            height=44,
            padding=ft.Padding(left=18, right=18, top=0, bottom=0),
            bgcolor=DARK,
            border_radius=8,
            alignment=ft.Alignment.CENTER,
            on_click=lambda e: navigate(route),
            ink=True,
        )

    def mode_card(title, description, route):
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        title,
                        size=20,
                        weight=ft.FontWeight.W_700,
                        color=DARK,
                    ),
                    ft.Text(
                        description,
                        size=14,
                        color=CARD_TEXT,
                    ),
                ],
                spacing=6,
                alignment=ft.MainAxisAlignment.END,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
            width=204,
            height=306,
            padding=24,
            bgcolor=CARD_BACKGROUND,
            border_radius=16,
            alignment=ft.Alignment.BOTTOM_LEFT,
            shadow=ft.BoxShadow(
                blur_radius=24,
                spread_radius=0,
                color="#40562747",
                offset=ft.Offset(0, 8),
            ),
            on_click=lambda e: navigate(route),
            ink=True,
        )

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(
                    "PixelRush",
                    size=24,
                    weight=ft.FontWeight.W_800,
                    color=DARK,
                ),
                ft.Row(
                    controls=[
                        nav_button(
                            ft.Icons.PERSON_OUTLINE,
                            "Профиль",
                            "/profile",
                        ),
                        nav_button(
                            ft.Icons.SHIELD_OUTLINED,
                            "Кланы",
                            "/clans",
                        ),
                        ft.Container(
                            content=ft.Text(
                                "Выйти",
                                size=16,
                                weight=ft.FontWeight.W_600,
                                color=DARK,
                            ),
                            padding=ft.Padding(
                                left=24, right=0, top=12, bottom=12
                            ),
                            margin=ft.Margin(left=8, top=0, right=0, bottom=0),
                            border=ft.Border(
                                left=ft.BorderSide(
                                    1, "#4D562747"
                                )
                            ),
                            on_click=lambda e: navigate("/login"),
                            ink=True,
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(left=24, right=24, top=20, bottom=20),
        width=960,
    )

    main_content = ft.Column(
        controls=[
            ft.Column(
                controls=[
                    ft.Text(
                        "Чем займёмся?",
                        size=36,
                        weight=ft.FontWeight.W_800,
                        color=DARK,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Выбери, куда хочешь отправиться.",
                        size=16,
                        weight=ft.FontWeight.W_500,
                        color=TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Row(
                controls=[
                    mode_card(
                        "Холст",
                        "Совместное рисование на холсте",
                        "/canvas",
                    ),
                    mode_card(
                        "Мини-игры",
                        "Быстрые командные игры",
                        "/minigames",
                    ),
                ],
                spacing=24,
                alignment=ft.MainAxisAlignment.CENTER,
                wrap=True,
            ),
        ],
        spacing=40,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        expand=True,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                header,
                main_content,
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        ),
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=[
                "#FFC59E",
                "#FF9F9A",
                "#E66277",
            ],
            stops=[0.0, 0.4, 1.0],
        ),
    )
