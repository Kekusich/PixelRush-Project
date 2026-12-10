import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    header,
    message_banner,
    primary_button,
    surface_panel,
    text_button,
)
from shared.enums.lobby import LobbyFormat, LobbyMode

@ft.component
def CreateLobbyView():
    page = ft.context.page
    api = get_api()

    mode, set_mode = ft.use_state(None)
    fmt, set_fmt = ft.use_state(None)
    submitting, set_submitting = ft.use_state(False)
    error_text, set_error_text = ft.use_state(None)

    def select_mode(new_mode: LobbyMode):
        set_mode(new_mode)
        set_fmt(None)
        set_error_text(None)

    async def handle_create(_):
        if submitting or mode is None or fmt is None:
            return
        set_submitting(True)
        set_error_text(None)
        try:
            lobby = await api.create_lobby(mode=mode, fmt=fmt)
            page.navigate(f"/minigames/lobby/{lobby.id}")
        except Exception as exc:
            set_error_text(humanize_error(exc))
            set_submitting(False)

    def option_pill(label: str, active: bool, on_click) -> ft.Container:
        return ft.Container(
            content=ft.Text(
                label,
                size=14,
                weight=ft.FontWeight.BOLD if active else ft.FontWeight.W_600,
                color=ft.Colors.WHITE if active else COLOR_DARK,
            ),
            bgcolor=COLOR_DARK if active else ft.Colors.with_opacity(0.6, ft.Colors.WHITE),
            border=ft.Border.all(1, COLOR_DARK if active else ft.Colors.with_opacity(0.12, COLOR_DARK)),
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=20, vertical=11),
            on_click=on_click,
            ink=True,
        )

    format_controls: list[ft.Control] = []
    if mode == LobbyMode.CLASH:
        format_controls = [
            option_pill("1×1", fmt == LobbyFormat.ONE_VS_ONE, lambda _: set_fmt(LobbyFormat.ONE_VS_ONE)),
            option_pill("2×2", fmt == LobbyFormat.TWO_VS_TWO, lambda _: set_fmt(LobbyFormat.TWO_VS_TWO)),
        ]
    elif mode == LobbyMode.CORRIDOR:
        format_controls = [
            option_pill("Дуэль", fmt == LobbyFormat.DUEL, lambda _: set_fmt(LobbyFormat.DUEL)),
            option_pill("Все против всех (4 игрока)", fmt == LobbyFormat.FFA, lambda _: set_fmt(LobbyFormat.FFA)),
        ]

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.navigate("/"),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    card_controls: list[ft.Control] = [
        ft.Column(
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text("Режим игры", size=14, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=12,
                    controls=[
                        option_pill(
                            "Столкновение",
                            mode == LobbyMode.CLASH,
                            lambda _: select_mode(LobbyMode.CLASH),
                        ),
                        option_pill(
                            "Коридор",
                            mode == LobbyMode.CORRIDOR,
                            lambda _: select_mode(LobbyMode.CORRIDOR),
                        ),
                    ],
                ),
            ],
        ),
    ]

    if mode is not None:
        card_controls.append(
            ft.Column(
                spacing=10,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("Формат игры", size=14, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                    ft.Row(
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=12,
                        wrap=True,
                        controls=format_controls,
                    ),
                ],
            )
        )

    if error_text:
        card_controls.append(message_banner(error_text))

    can_submit = mode is not None and fmt is not None and not submitting
    card_controls.append(
        ft.Container(
            padding=ft.Padding.only(top=10),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=16,
                controls=[
                    primary_button(
                        "Создание..." if submitting else "Создать новое лобби",
                        on_click=lambda e: page.run_task(handle_create, e),
                        disabled=not can_submit,
                    ),
                    text_button("Отмена", on_click=lambda _: page.navigate("/minigames")),
                ],
            ),
        )
    )

    return ft.View(
        route="/minigames/create",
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
                        ft.Container(height=16),
                        ft.Text(
                            "Создание лобби",
                            size=30,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_DARK,
                        ),
                        ft.Text(
                            "Выбери режим и формат игры",
                            size=14,
                            color=COLOR_LIGHT_DARK,
                        ),
                        ft.Container(height=20),
                        ft.Container(
                            width=460,
                            content=surface_panel(
                                padding=ft.Padding.symmetric(horizontal=28, vertical=28),
                                radius=18,
                                content=ft.Column(
                                    spacing=22,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=card_controls,
                                ),
                            ),
                        ),
                    ],
                ),
            )
        ],
    )
