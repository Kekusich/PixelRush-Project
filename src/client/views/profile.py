import datetime

import flet as ft

from client.api_client import get_api, humanize_error
from client.styles import (
    COLOR_ACCENT,
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    avatar,
    base_card,
    header,
    info_list,
    info_row,
    message_banner,
    nav_button,
    page_wrapper,
)

MONTHS_RU = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]


def user_field(user: dict, *keys):
    """Первое непустое значение среди допустимых имён полей пользователя."""
    for key in keys:
        value = user.get(key)
        if value:
            return value
    return None


def clan_name(user: dict) -> str | None:
    clan = user.get("clan")
    if isinstance(clan, dict):
        return clan.get("name")
    if isinstance(clan, str):
        return clan
    return user_field(user, "clan_name")


def format_date(value) -> str:
    if not isinstance(value, str) or not value:
        return "—"
    try:
        moment = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return value
    return f"{moment.day} {MONTHS_RU[moment.month - 1]} {moment.year}"


def format_number(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


@ft.component
def ProfileView():
    page = ft.context.page
    api = get_api()

    user, set_user = ft.use_state(api.current_user)
    error_text, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(api.current_user is None)

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    async def load_user():
        if not api.token:
            set_loading(False)
            return
        try:
            set_error("")
            set_user(await api.refresh_user())
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    ft.use_effect(load_user, [api.token])

    if not api.token:
        return ft.View(
            route="/profile",
            padding=0,
            bgcolor=ft.Colors.TRANSPARENT,
            controls=[
                page_wrapper(
                    ft.Column(
                        [ft.ProgressRing()],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            ],
        )

    if user is None:
        body = [
            ft.Container(height=80),
            ft.Column(
                [ft.ProgressRing()],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ]
    else:
        name = user_field(user, "nickname", "name") or "Игрок"
        email = user_field(user, "email") or "—"
        avatar_src = user_field(user, "avatar_url", "avatar")
        pixels = format_number(user_field(user, "pixels_placed", "pixels"))
        registered = format_date(user_field(user, "created_at", "registered_at"))

        if user_field(user, "clan"):
            clan_control = ft.GestureDetector(
                content=ft.Text(
                    clan_name(user) or "Клан",
                    size=18,
                    weight=ft.FontWeight.W_600,
                    color=COLOR_ACCENT,
                ),
                on_tap=lambda _: page.push_route("/clans"),
                mouse_cursor=ft.MouseCursor.CLICK,
            )
        else:
            clan_control = ft.Text(
                "Нет клана",
                size=18,
                weight=ft.FontWeight.W_600,
                color=COLOR_LIGHT_DARK,
            )

        profile_card = base_card(
            ft.Row(
                [
                    avatar(image_src=avatar_src),
                    ft.Column(
                        [
                            ft.Text(
                                name,
                                size=26,
                                weight=ft.FontWeight.W_800,
                                color=COLOR_DARK,
                            ),
                            ft.Text(email, size=15, color=COLOR_LIGHT_DARK),
                        ],
                        spacing=4,
                    ),
                ],
                spacing=24,
            ),
            width=960,
            padding=ft.Padding.all(28),
        )

        info_card = info_list(
            [
                info_row("Клан", clan_control),
                info_row(
                    "Дата регистрации",
                    ft.Text(
                        registered,
                        size=18,
                        weight=ft.FontWeight.W_600,
                        color=COLOR_DARK,
                    ),
                ),
            ]
        )

        pixels_card = base_card(
            ft.Column(
                [
                    ft.Text(
                        "Поставленные пиксели",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Row(
                        [
                            ft.Text(
                                f"{pixels:,}".replace(",", " "),
                                size=40,
                                weight=ft.FontWeight.W_800,
                                color=COLOR_DARK,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                ],
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=360,
            padding=ft.Padding.all(28),
        )

        body = [
            profile_card,
            ft.Container(height=32),
            info_card,
            ft.Container(height=32),
            pixels_card,
        ]

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            right_controls=[
                nav_button(
                    "На главную",
                    icon=ft.Icons.HOME_OUTLINED,
                    on_click=lambda _: page.push_route("/"),
                ),
            ],
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1040,
    )

    head = ft.Container(
        content=ft.Row(
            [
                ft.Text(
                    "Личный кабинет",
                    size=36,
                    weight=ft.FontWeight.BOLD,
                    color=COLOR_DARK,
                ),
                nav_button(
                    "Редактировать профиль",
                    icon=ft.Icons.EDIT_OUTLINED,
                    on_click=lambda _: page.push_route("/profile-edit"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        max_width=960,
    )

    return ft.View(
        route="/profile",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                content=ft.Column(
                    [
                        ft.Row([top_bar], alignment=ft.MainAxisAlignment.CENTER),
                        ft.Container(height=8),
                        head,
                        ft.Container(height=32),
                        message_banner(error_text, COLOR_ERROR)
                        if error_text
                        else ft.Container(),
                        *body,
                        ft.Container(height=60),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True,
                ),
                gradient=PAGE_GRADIENT,
                expand=True,
                padding=ft.Padding.all(20),
            )
        ],
    )
