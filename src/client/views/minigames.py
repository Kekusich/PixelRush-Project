import asyncio

import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    compact_button,
    header,
    message_banner,
    primary_button,
    styled_dropdown,
    surface_panel,
)
from shared.enums.lobby import LobbyFormat, LobbyMode
from shared.schemas.lobby import LobbyListItem

MODE_LABELS: dict[LobbyMode, str] = {
    LobbyMode.CLASH: "Столкновение",
    LobbyMode.CORRIDOR: "Коридор",
}

FORMAT_LABELS: dict[LobbyFormat, str] = {
    LobbyFormat.ONE_VS_ONE: "1×1",
    LobbyFormat.TWO_VS_TWO: "2×2",
    LobbyFormat.DUEL: "Дуэль",
    LobbyFormat.FFA: "Все против всех",
}


@ft.component
def MinigamesView():
    page = ft.context.page
    api = get_api()

    lobbies, set_lobbies = ft.use_state([])
    selected_mode, set_selected_mode = ft.use_state(None)
    selected_format, set_selected_format = ft.use_state(None)
    loading, set_loading = ft.use_state(True)
    error_text, set_error_text = ft.use_state(None)

    async def load_lobbies(
        mode: LobbyMode | None = selected_mode,
        fmt: LobbyFormat | None = selected_format,
        silent: bool = False,
    ):
        if not silent:
            set_loading(True)
        set_error_text(None)
        try:
            items = await api.list_lobbies(mode=mode, fmt=fmt)
            set_lobbies(items)
        except Exception as exc:
            if not silent:
                set_error_text(humanize_error(exc))
        finally:
            if not silent:
                set_loading(False)

    def sync_effect():
        if page.route != "/minigames":
            return None

        flag = {"cancelled": False}

        async def poll_loop():
            await load_lobbies(selected_mode, selected_format, silent=False)
            while not flag["cancelled"] and page.route == "/minigames":
                await asyncio.sleep(3)
                if flag["cancelled"] or page.route != "/minigames":
                    break
                await load_lobbies(selected_mode, selected_format, silent=True)

        page.run_task(poll_loop)
        return lambda: flag.__setitem__("cancelled", True)

    ft.use_effect(sync_effect, [page.route, selected_mode, selected_format])

    def on_mode_change(e: ft.ControlEvent):
        val = e.control.value
        new_mode = LobbyMode(val) if val else None
        set_selected_mode(new_mode)
        set_selected_format(None)

    def on_format_change(e: ft.ControlEvent):
        val = e.control.value
        new_fmt = LobbyFormat(val) if val else None
        set_selected_format(new_fmt)

    async def handle_join(lobby_id: str):
        set_error_text(None)
        try:
            await api.join_lobby(lobby_id)
            page.navigate(f"/minigames/lobby/{lobby_id}")
        except Exception as exc:
            set_error_text(humanize_error(exc))

    format_options: list[ft.dropdown.Option] = [ft.dropdown.Option(key="", text="Любой")]
    if selected_mode == LobbyMode.CLASH:
        format_options.extend([
            ft.dropdown.Option(key=LobbyFormat.ONE_VS_ONE.value, text="1×1"),
            ft.dropdown.Option(key=LobbyFormat.TWO_VS_TWO.value, text="2×2"),
        ])
    elif selected_mode == LobbyMode.CORRIDOR:
        format_options.extend([
            ft.dropdown.Option(key=LobbyFormat.DUEL.value, text="Дуэль"),
            ft.dropdown.Option(key=LobbyFormat.FFA.value, text="Все против всех"),
        ])
    else:
        format_options.extend([
            ft.dropdown.Option(key=LobbyFormat.ONE_VS_ONE.value, text="1×1"),
            ft.dropdown.Option(key=LobbyFormat.TWO_VS_TWO.value, text="2×2"),
            ft.dropdown.Option(key=LobbyFormat.DUEL.value, text="Дуэль"),
            ft.dropdown.Option(key=LobbyFormat.FFA.value, text="Все против всех"),
        ])

    def build_lobby_row(item: LobbyListItem) -> ft.Control:
        is_full = item.current_players >= item.max_players
        info_text = f"{FORMAT_LABELS[item.format]} · {item.current_players} / {item.max_players} участников"
        return ft.Container(
            padding=ft.Padding.symmetric(horizontal=22, vertical=16),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(MODE_LABELS[item.mode], size=16, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                    ft.Row(
                        spacing=18,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(info_text, size=13, color=COLOR_LIGHT_DARK),
                            compact_button(
                                "Мест нет" if is_full else "Войти",
                                on_click=lambda _, lid=item.id: page.run_task(handle_join, lid),
                                disabled=is_full,
                            ),
                        ],
                    ),
                ],
            ),
        )

    row_controls: list[ft.Control] = []
    for idx, item in enumerate(lobbies):
        if idx > 0:
            row_controls.append(
                ft.Divider(height=1, thickness=1, color=ft.Colors.with_opacity(0.12, COLOR_DARK))
            )
        row_controls.append(build_lobby_row(item))

    filter_bar = surface_panel(
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        radius=14,
        content=ft.Row(
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Режим:", size=13, color=COLOR_LIGHT_DARK, weight=ft.FontWeight.W_600),
                        styled_dropdown(
                            value=selected_mode.value if selected_mode else "",
                            options=[
                                ft.dropdown.Option(key="", text="Все режимы"),
                                ft.dropdown.Option(key=LobbyMode.CLASH.value, text="Столкновение"),
                                ft.dropdown.Option(key=LobbyMode.CORRIDOR.value, text="Коридор"),
                            ],
                            on_select=on_mode_change,
                            width=165,
                        ),
                    ],
                ),
                ft.Row(
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("Формат:", size=13, color=COLOR_LIGHT_DARK, weight=ft.FontWeight.W_600),
                        styled_dropdown(
                            value=selected_format.value if selected_format else "",
                            options=format_options,
                            on_select=on_format_change,
                            width=185,
                        ),
                    ],
                ),
            ],
        ),
    )

    if loading:
        inner_body = ft.Container(
            alignment=ft.Alignment.CENTER,
            expand=True,
            content=ft.ProgressRing(color=COLOR_DARK),
        )
    elif row_controls:
        inner_body = ft.Column(
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
            controls=row_controls,
        )
    else:
        inner_body = ft.Container(
            alignment=ft.Alignment.CENTER,
            expand=True,
            content=ft.Text("Активных лобби пока нет", size=15, color=COLOR_LIGHT_DARK),
        )

    list_body = ft.Container(
        height=440,
        content=inner_body,
    )

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.navigate("/"),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    return ft.View(
        route="/minigames",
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
                        ft.Container(
                            width=760,
                            padding=ft.Padding.symmetric(horizontal=20, vertical=10),
                            content=ft.Column(
                                spacing=18,
                                controls=[
                                    ft.Row(
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[
                                            ft.Text(
                                                "Мини-игры",
                                                size=30,
                                                weight=ft.FontWeight.BOLD,
                                                color=COLOR_DARK,
                                            ),
                                            primary_button(
                                                "Создать лобби",
                                                on_click=lambda _: page.navigate("/minigames/create"),
                                            ),
                                        ],
                                    ),
                                    filter_bar,
                                    *([message_banner(error_text)] if error_text else []),
                                    surface_panel(padding=0, radius=16, content=list_body),
                                ],
                            ),
                        ),
                    ],
                ),
            )
        ],
    )
