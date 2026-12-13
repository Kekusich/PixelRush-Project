import flet as ft

from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    header,
    primary_button,
    surface_panel,
)


@ft.component
def MatchResultView():
    page = ft.context.page
    api = get_api()
    result = getattr(api, "last_match_result", None) or {}

    did_win: bool = bool(result.get("did_win", False))
    winner_nickname: str | None = result.get("winner_nickname")
    win_reason: str = result.get("win_reason") or "Матч завершен"

    def leave_to(route: str):
        api.last_match_result = None
        page.navigate(route)

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: leave_to("/"),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    return ft.View(
        route="/minigames/match/result",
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
                        ft.Container(height=36),
                        ft.Container(
                            width=460,
                            padding=ft.Padding.symmetric(horizontal=20),
                            content=surface_panel(
                                padding=32,
                                radius=18,
                                content=ft.Column(
                                    spacing=14,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Text(
                                            "Победа!" if did_win else "Поражение",
                                            size=34,
                                            weight=ft.FontWeight.BOLD,
                                            color="#16A34A" if did_win else COLOR_ERROR,
                                        ),
                                        ft.Text(
                                            f"Победитель: {winner_nickname}"
                                            if winner_nickname
                                            else "Матч завершен без победителя",
                                            size=16,
                                            weight=ft.FontWeight.BOLD,
                                            color=COLOR_DARK,
                                        ),
                                        ft.Text(
                                            win_reason,
                                            size=14,
                                            color=COLOR_LIGHT_DARK,
                                            text_align=ft.TextAlign.CENTER,
                                        ),
                                        ft.Container(height=10),
                                        primary_button(
                                            "Вернуться к списку лобби",
                                            on_click=lambda _: leave_to("/minigames"),
                                        ),
                                    ],
                                ),
                            ),
                        ),
                    ],
                ),
            )
        ],
    )