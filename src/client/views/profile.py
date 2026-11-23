import flet as ft


DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"


def create_profile_page(page: ft.Page):

    def navigate(route: str):
        page.navigate(route)

    def action_button(text, route):
        return ft.Container(
            content=ft.Text(
                text,
                size=16,
                weight=ft.FontWeight.W_600,
                color="#FFFFFF",
            ),
            bgcolor=DARK,
            border_radius=8,
            padding=ft.Padding(
                left=22,
                right=22,
                top=12,
                bottom=12,
            ),
            alignment=ft.Alignment.CENTER,
            on_click=lambda e: navigate(route),
            ink=True,
        )

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(
                    "PixelRush",
                    size=30,
                    weight=ft.FontWeight.W_600,
                    color=DARK,
                ),
                action_button("На главную", "/"),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        width=960,
    )

    page_heading = ft.Row(
    controls=[
        ft.Text(
            "Личный кабинет",
            size=36,
            weight=ft.FontWeight.W_800,
            color=DARK,
        ),
        ft.Container(
            content=ft.Text(
                "Редактировать профиль",
                size=14,
                weight=ft.FontWeight.W_600,
                color="#FFFFFF",
            ),
            bgcolor=DARK,
            border_radius=8,
            padding=ft.Padding(
                left=16,
                right=16,
                top=9,
                bottom=9,
            ),
            alignment=ft.Alignment.CENTER,
            on_click=lambda e: navigate("/profile-edit"),
            ink=True,
        ),
    ],
    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    vertical_alignment=ft.CrossAxisAlignment.CENTER,
    width=960,
)

    avatar = ft.Container(
        content=ft.Text(
            "Нет аватара",
            size=13,
            color="#AD4161",
            text_align=ft.TextAlign.CENTER,
        ),
        width=96,
        height=96,
        bgcolor="#FFF3E9",
        border_radius=48,
        alignment=ft.Alignment.CENTER,
    )

    player_info = ft.Column(
        controls=[
            ft.Text(
                "Игрок 1",
                size=26,
                weight=ft.FontWeight.W_800,
                color=DARK,
            ),
            ft.Text(
                "you@example.com",
                size=15,
                color=TEXT_SECONDARY,
            ),
        ],
        spacing=4,
        alignment=ft.MainAxisAlignment.CENTER,
    )

    profile_card = ft.Container(
        content=ft.Row(
            controls=[
                avatar,
                player_info,
            ],
            spacing=24,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            wrap=True,
        ),
        padding=28,
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#40562747",
            offset=ft.Offset(0, 8),
        ),
        width=960,
    )

    def info_row(label, value, route=None):

        if route:
            value_control = ft.TextButton(
                content=ft.Text(
                    value,
                    size=17,
                    weight=ft.FontWeight.W_600,
                    color=DARK_HOVER,
                ),
                on_click=lambda e: navigate(route),
                style=ft.ButtonStyle(
                    padding=0,
                ),
            )
        else:
            value_control = ft.Text(
                value,
                size=17,
                weight=ft.FontWeight.W_600,
                color=DARK,
                text_align=ft.TextAlign.RIGHT,
            )

        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(
                        label,
                        size=16,
                        weight=ft.FontWeight.W_500,
                        color=TEXT_SECONDARY,
                    ),
                    ft.Container(
                        content=value_control,
                        alignment=ft.Alignment.CENTER_RIGHT,
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(
                left=24,
                right=24,
                top=18,
                bottom=18,
            ),
            width=960,
        )

    info_card = ft.Container(
        content=ft.Column(
            controls=[
                info_row("Клан", "Клан 1", "/clan"),

                ft.Container(
                    height=1,
                    bgcolor="#26562747",
                ),

                info_row(
                    "Дата регистрации",
                    "1 января 2026",
                ),
            ],
            spacing=0,
        ),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#40562747",
            offset=ft.Offset(0, 8),
        ),
        width=960,
    )

    pixels_card = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(
                    "1 248",
                    size=40,
                    weight=ft.FontWeight.W_800,
                    color=DARK,
                ),
                ft.Text(
                    "пикселей",
                    size=16,
                    weight=ft.FontWeight.W_500,
                    color=TEXT_SECONDARY,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=28,
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#40562747",
            offset=ft.Offset(0, 8),
        ),
        width=360,
    )

    content = ft.Column(
        controls=[
            page_heading,
            profile_card,
            info_card,

            ft.Text(
                "Поставленные пиксели",
                size=22,
                weight=ft.FontWeight.W_800,
                color=DARK,
            ),

            pixels_card,
        ],
        spacing=24,
        horizontal_alignment=ft.CrossAxisAlignment.START,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                header,

                ft.Container(
                    content=content,
                    width=960,
                ),
            ],
            spacing=48,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        ),
        expand=True,
        padding=ft.Padding(
            left=32,
            right=32,
            top=32,
            bottom=32,
        ),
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