from datetime import datetime

import flet as ft

from client.api_client import humanize_error
from client.config import API_BASE_URL
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    header,
    message_banner,
    nav_button,
    primary_button,
    surface_panel,
)

MONTHS = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


def _format_date(raw_dt: str | None) -> str:
    if not raw_dt:
        return "—"
    try:
        dt = datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
        return f"{dt.day} {MONTHS[dt.month - 1]} {dt.year}"
    except ValueError:
        return raw_dt


def _format_pixels(count: int) -> str:
    return f"{count:,}".replace(",", " ")


def avatar_circle(avatar_url: str | None, size: int = 84) -> ft.Container:
    if avatar_url:
        return ft.Container(
            width=size,
            height=size,
            border_radius=size // 2,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor=ft.Colors.WHITE,
            content=ft.Image(src=avatar_url, width=size, height=size, fit=ft.BoxFit.COVER),
        )
    return ft.Container(
        width=size,
        height=size,
        border_radius=size // 2,
        bgcolor=ft.Colors.WHITE,
        alignment=ft.Alignment.CENTER,
        content=ft.Text("Нет аватара", size=12, color=COLOR_LIGHT_DARK),
    )


@ft.component
def ProfileView():
    page = ft.context.page
    api = get_api()

    user, set_user = ft.use_state(api.current_user)
    clan_name, set_clan_name = ft.use_state(None)
    error_text, set_error_text = ft.use_state(None)

    async def load_profile():
        try:
            fresh = await api.refresh_me()
            set_user(fresh)
            if fresh.get("clan_id"):
                try:
                    clan = await api.get_clan(fresh["clan_id"])
                    set_clan_name(clan.name)
                except Exception:
                    set_clan_name(None)
            else:
                set_clan_name(None)
        except Exception as exc:
            set_error_text(humanize_error(exc))

    ft.use_effect(lambda: load_profile(), [])

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.navigate("/"),
            right_controls=[
                nav_button("На главную", on_click=lambda _: page.navigate("/")),
            ],
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    if user is None:
        return ft.View(
            route="/profile",
            padding=0,
            bgcolor=ft.Colors.TRANSPARENT,
            controls=[
                ft.Container(
                    gradient=PAGE_GRADIENT,
                    expand=True,
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row([top_bar], alignment=ft.MainAxisAlignment.CENTER),
                            ft.Container(height=60),
                            ft.ProgressRing(color=COLOR_DARK),
                        ],
                    ),
                )
            ],
        )

    user_card = surface_panel(
        padding=ft.Padding.symmetric(horizontal=28, vertical=22),
        radius=16,
        content=ft.Row(
            spacing=22,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                avatar_circle(user.get("avatar_url"), size=84),
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Text(
                            user.get("nickname", ""),
                            size=22,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_DARK,
                        ),
                        ft.Text(
                            user.get("email", ""),
                            size=14,
                            color=COLOR_LIGHT_DARK,
                        ),
                    ],
                ),
            ],
        ),
    )

    if user is not None and user.get("clan_id"):
        clan_row_control = ft.Container(
            content=ft.Text(
                clan_name or "…",
                size=14,
                weight=ft.FontWeight.BOLD,
                color=COLOR_DARK,
            ),
            on_click=lambda _: page.navigate(f"/clan/{user['clan_id']}"),
            ink=True,
        )
    else:
        clan_row_control = ft.Text("Нет клана", size=14, weight=ft.FontWeight.BOLD, color=COLOR_DARK)

    meta_card = surface_panel(
        padding=0,
        radius=16,
        content=ft.Column(
            spacing=0,
            controls=[
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=26, vertical=18),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Клан", size=14, color=COLOR_LIGHT_DARK),
                            clan_row_control,
                        ],
                    ),
                ),
                ft.Divider(height=1, thickness=1, color=ft.Colors.with_opacity(0.12, COLOR_DARK)),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=26, vertical=18),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text("Дата регистрации", size=14, color=COLOR_LIGHT_DARK),
                            ft.Text(
                                _format_date(user.get("created_at")),
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                color=COLOR_DARK,
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )

    pixels_card = ft.Container(
        width=320,
        content=surface_panel(
            padding=ft.Padding.symmetric(horizontal=26, vertical=20),
            radius=16,
            content=ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.END,
                controls=[
                    ft.Text(
                        _format_pixels(int(user.get("pixels_placed", 0))),
                        size=32,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                    ),
                    ft.Container(
                        padding=ft.Padding.only(bottom=5),
                        content=ft.Text("пикселей", size=14, color=COLOR_LIGHT_DARK),
                    ),
                ],
            ),
        ),
    )

    return ft.View(
        route="/profile",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                gradient=PAGE_GRADIENT,
                expand=True,
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row([top_bar], alignment=ft.MainAxisAlignment.CENTER),
                        ft.Container(
                            width=760,
                            padding=ft.Padding.symmetric(horizontal=20, vertical=10),
                            content=ft.Column(
                                spacing=20,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(
                                                "Личный кабинет",
                                                size=30,
                                                weight=ft.FontWeight.BOLD,
                                                color=COLOR_DARK,
                                            ),
                                            primary_button(
                                                "Редактировать профиль",
                                                on_click=lambda _: page.navigate("/profile/edit"),
                                            ),
                                        ],
                                    ),
                                    *([message_banner(error_text)] if error_text else []),
                                    user_card,
                                    meta_card,
                                    ft.Column(
                                        spacing=10,
                                        controls=[
                                            ft.Text(
                                                "Поставленные пиксели",
                                                size=17,
                                                weight=ft.FontWeight.BOLD,
                                                color=COLOR_DARK,
                                            ),
                                            pixels_card,
                                        ],
                                    ),
                                ],
                            ),
                        ),
                    ],
                ),
            )
        ],
    )