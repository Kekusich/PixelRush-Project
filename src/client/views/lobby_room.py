import flet as ft
import asyncio
import time

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    header,
    message_banner,
    primary_button,
    surface_panel,
    text_button,
)
from client.ws_client import WsClient
from shared.enums.lobby import LobbyFormat, LobbyMode, Team
from shared.enums.ws import WsChannel
from shared.schemas.lobby import LobbyPlayer, LobbyStateResponse, LobbyStatus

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

AZURE_ACCENT = "#1D4ED8"
RUBY_ACCENT = "#B91C1C"


@ft.component
def LobbyRoomView():
    page = ft.context.page
    api = get_api()
    lobby_id = page.route.removeprefix("/minigames/lobby/").strip("/")

    lobby, set_lobby = ft.use_state(None)
    countdown_sec, set_countdown_sec = ft.use_state(5)
    error_text, set_error_text = ft.use_state(None)
    ws_ref = ft.use_ref(None)
    lobby_ref = ft.use_ref(None)

    user_dict = api.current_user or {}
    current_user_id = user_dict.get("user_id") or user_dict.get("id")


    def show_snack(text: str):
        page.overlay.append(
            ft.SnackBar(
                content=ft.Text(text, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
                bgcolor=COLOR_DARK,
                open=True,
            )
        )
        page.update()

    async def on_ws_message(data):
        if not isinstance(data, dict):
            return
        msg_type = data.get("type")
        if msg_type == "lobby_state":
            new_lobby = LobbyStateResponse.model_validate(data["lobby"])
            prev_lobby = lobby_ref.current
            if (
                prev_lobby is not None
                and prev_lobby.creator_id != current_user_id
                and new_lobby.creator_id == current_user_id
            ):
                show_snack("Вы были автоматически назначены создателем лобби (прошлый владелец вышел)")
            lobby_ref.current = new_lobby
            set_lobby(new_lobby)
        elif msg_type == "kicked_from_lobby":
            client = ws_ref.current
            ws_ref.current = None
            if client is not None:
                page.run_task(client.close)
            show_snack(data.get("reason", "Создатель исключил вас из лобби"))
            page.navigate("/minigames")
        elif msg_type == "match_started":
            client = ws_ref.current
            ws_ref.current = None
            if client is not None:
                page.run_task(client.close)
            page.navigate(f"/minigames/match/corridor/{data['match_id']}")
        elif msg_type == "error":
            set_error_text(data.get("message", "Ошибка лобби"))

    async def start():
        if not api.token:
            page.navigate("/auth/login")
            return
        try:
            initial = await api.join_lobby(lobby_id)
            lobby_ref.current = initial
            set_lobby(initial)
        except Exception as exc:
            set_error_text(humanize_error(exc))
            return

        client = WsClient(on_message=on_ws_message)
        ws_ref.current = client
        await client.connect(
            WsChannel.LOBBY.value,
            token=api.token,
            query_params={"lobby_id": lobby_id},
        )

    def mount_effect():
        page.run_task(start)

        def cleanup():
            client = ws_ref.current
            ws_ref.current = None
            if client is not None:
                page.run_task(client.close)

        return cleanup

    ft.use_effect(mount_effect, [])

    def countdown_effect():
        flag = {"cancelled": False}

        async def tick():
            while not flag["cancelled"]:
                if lobby is not None and lobby.status == LobbyStatus.COUNTDOWN and lobby.countdown_ends_at:
                    rem = max(1, int(round(lobby.countdown_ends_at - time.time())))
                    set_countdown_sec(rem)
                await asyncio.sleep(0.25)

        if lobby is not None and lobby.status == LobbyStatus.COUNTDOWN:
            page.run_task(tick)

        return lambda: flag.__setitem__("cancelled", True)

    ft.use_effect(countdown_effect, [lobby.status if lobby else None, lobby.countdown_ends_at if lobby else None])

    def send_ws(payload: dict):
        set_error_text(None)
        client = ws_ref.current
        if client is None or not client.send(payload):
            set_error_text("Нет соединения с сервером")

    async def leave_and_exit(_=None):
        client = ws_ref.current
        ws_ref.current = None
        if client is not None:
            await client.close()
        try:
            await api.leave_lobby(lobby_id)
        except Exception:
            pass
        page.navigate("/minigames")

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.run_task(leave_and_exit),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    def wrap_screen(body_controls: list[ft.Control], width: int = 760) -> ft.View:
        return ft.View(
            route=f"/minigames/lobby/{lobby_id}",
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
                                width=width,
                                padding=ft.Padding.symmetric(horizontal=20, vertical=10),
                                content=ft.Column(spacing=18, controls=body_controls),
                            ),
                        ],
                    ),
                )
            ],
        )

    if lobby is None:
        return wrap_screen(
            width=460,
            body_controls=[
                surface_panel(
                    padding=28,
                    radius=18,
                    content=ft.Column(
                        spacing=16,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            message_banner(error_text)
                            if error_text
                            else ft.ProgressRing(color=COLOR_DARK),
                            text_button(
                                "Вернуться к списку лобби",
                                on_click=lambda _: page.navigate("/minigames"),
                            ),
                        ],
                    ),
                )
            ],
        )

    is_creator = lobby.creator_id == current_user_id
    is_countdown = lobby.status == LobbyStatus.COUNTDOWN

    if lobby.mode == LobbyMode.CLASH and any(p.user_id == current_user_id for p in lobby.unassigned):
        team_cap = lobby.max_players // 2
        azure_players = (lobby.teams or {}).get(Team.AZURE, [])
        ruby_players = (lobby.teams or {}).get(Team.RUBY, [])
        can_join_azure = len(azure_players) < team_cap
        can_join_ruby = len(ruby_players) < team_cap

        def team_choice_card(title: str, accent: str, count: int, team: Team) -> ft.Container:
            return ft.Container(
                width=190,
                bgcolor=ft.Colors.with_opacity(0.65, ft.Colors.WHITE),
                border=ft.Border.all(2, accent),
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=16, vertical=18),
                on_click=lambda _: send_ws({"type": "select_team", "team": team.value}),
                ink=True,
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        ft.Text(title, size=15, weight=ft.FontWeight.BOLD, color=accent),
                        ft.Text(f"{count} / {team_cap} игроков", size=12, color=COLOR_LIGHT_DARK),
                    ],
                ),
            )

        team_choices: list[ft.Control] = []
        if can_join_azure:
            team_choices.append(
                team_choice_card("Команда лазурных", AZURE_ACCENT, len(azure_players), Team.AZURE)
            )
        if can_join_ruby:
            team_choices.append(
                team_choice_card("Команда рубиновых", RUBY_ACCENT, len(ruby_players), Team.RUBY)
            )

        return wrap_screen(
            width=480,
            body_controls=[
                ft.Container(height=12),
                surface_panel(
                    padding=28,
                    radius=18,
                    content=ft.Column(
                        spacing=18,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text("Выберите команду", size=22, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                            ft.Text(
                                f"{MODE_LABELS[lobby.mode]} · {FORMAT_LABELS[lobby.format]}",
                                size=13,
                                color=COLOR_LIGHT_DARK,
                            ),
                            *([message_banner(error_text)] if error_text else []),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                spacing=14,
                                controls=team_choices,
                            ),
                            text_button(
                                "Вернуться к списку лобби",
                                on_click=lambda e: page.run_task(leave_and_exit, e),
                            ),
                        ],
                    ),
                ),
            ],
        )

    def render_slot(player: LobbyPlayer | None) -> ft.Control:
        if player is None:
            return ft.Container(
                height=38,
                alignment=ft.Alignment.CENTER_LEFT,
                content=ft.Text(
                    "Свободное место",
                    size=14,
                    color=COLOR_LIGHT_DARK,
                    italic=True,
                ),
            )

        is_me = player.user_id == current_user_id
        is_host = player.user_id == lobby.creator_id

        left_controls: list[ft.Control] = [
            ft.Text(
                player.nickname,
                size=14,
                weight=ft.FontWeight.W_600,
                color=COLOR_DARK,
            ),
        ]
        if is_host:
            left_controls.append(
                ft.Container(
                    bgcolor=ft.Colors.with_opacity(0.12, COLOR_DARK),
                    border_radius=6,
                    padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                    content=ft.Text(
                        "СОЗДАТЕЛЬ",
                        size=10,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                    ),
                )
            )

        right_controls: list[ft.Control] = []
        if is_me:
            right_controls.append(
                ft.Text("ТЫ", size=11, weight=ft.FontWeight.BOLD, color=COLOR_LIGHT_DARK)
            )
        if is_creator and not is_me:
            right_controls.append(
                ft.Container(
                    content=ft.Icon(ft.Icons.CLOSE, size=16, color=COLOR_ERROR),
                    tooltip="Исключить игрока",
                    on_click=lambda _, uid=player.user_id: send_ws(
                        {"type": "kick_player", "target_user_id": uid}
                    ),
                    padding=4,
                )
            )

        return ft.Container(
            height=38,
            alignment=ft.Alignment.CENTER_LEFT,
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=left_controls,
                    ),
                    ft.Row(spacing=8, controls=right_controls),
                ],
            ),
        )

    def build_roster_card(
        members: list[LobbyPlayer],
        capacity: int,
        header_title: str | None = None,
        switch_team: Team | None = None,
    ) -> ft.Control:
        slots: list[LobbyPlayer | None] = [*members] + [None] * (capacity - len(members))
        slot_rows: list[ft.Control] = []
        for idx, slot_player in enumerate(slots):
            if idx > 0:
                slot_rows.append(
                    ft.Divider(height=1, thickness=1, color=ft.Colors.with_opacity(0.1, COLOR_DARK))
                )
            slot_rows.append(render_slot(slot_player))

        card_items: list[ft.Control] = []
        if header_title is not None:
            card_items.extend([
                ft.Text(
                    header_title.upper(),
                    size=11,
                    weight=ft.FontWeight.BOLD,
                    color=COLOR_LIGHT_DARK,
                ),
                ft.Divider(height=1, thickness=1, color=ft.Colors.with_opacity(0.12, COLOR_DARK)),
            ])
        card_items.append(ft.Column(spacing=4, controls=slot_rows))

        if switch_team is not None:
            card_items.append(
                ft.Container(
                    padding=ft.Padding.only(top=4),
                    content=text_button(
                        "Перейти в команду",
                        on_click=lambda _, t=switch_team: send_ws({"type": "select_team", "team": t.value}),
                    ),
                )
            )

        return surface_panel(
            padding=ft.Padding.symmetric(horizontal=22, vertical=18),
            radius=16,
            content=ft.Column(spacing=10, controls=card_items),
        )

    info_header_card = surface_panel(
        padding=ft.Padding.symmetric(horizontal=26, vertical=22),
        radius=16,
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Text("Лобби", size=28, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                ft.Row(
                    spacing=20,
                    wrap=True,
                    controls=[
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Text("Режим:", size=13, color=COLOR_LIGHT_DARK),
                                ft.Text(
                                    MODE_LABELS[lobby.mode],
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=COLOR_DARK,
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Text("Формат:", size=13, color=COLOR_LIGHT_DARK),
                                ft.Text(
                                    FORMAT_LABELS[lobby.format],
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=COLOR_DARK,
                                ),
                            ],
                        ),
                        ft.Row(
                            spacing=4,
                            controls=[
                                ft.Text("Участники:", size=13, color=COLOR_LIGHT_DARK),
                                ft.Text(
                                    f"{lobby.current_players} / {lobby.max_players}",
                                    size=13,
                                    weight=ft.FontWeight.BOLD,
                                    color=COLOR_DARK,
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    )

    if lobby.mode == LobbyMode.CLASH:
        team_cap = lobby.max_players // 2
        azure_list = (lobby.teams or {}).get(Team.AZURE, [])
        ruby_list = (lobby.teams or {}).get(Team.RUBY, [])
        in_azure = any(p.user_id == current_user_id for p in azure_list)
        in_ruby = any(p.user_id == current_user_id for p in ruby_list)

        roster_section = ft.Row(
            spacing=18,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Container(
                    expand=True,
                    content=build_roster_card(
                        header_title="Команда лазурных",
                        members=azure_list,
                        capacity=team_cap,
                        switch_team=Team.AZURE if (not in_azure and len(azure_list) < team_cap) else None,
                    ),
                ),
                ft.Container(
                    expand=True,
                    content=build_roster_card(
                        header_title="Команда рубиновых",
                        members=ruby_list,
                        capacity=team_cap,
                        switch_team=Team.RUBY if (not in_ruby and len(ruby_list) < team_cap) else None,
                    ),
                ),
            ],
        )
    else:
        roster_section = build_roster_card(
            members=lobby.players or [],
            capacity=lobby.max_players,
        )

    footer_controls: list[ft.Control] = []
    if is_countdown:
        footer_controls.append(
            ft.Container(
                bgcolor=COLOR_DARK,
                border_radius=12,
                padding=ft.Padding.symmetric(horizontal=18, vertical=12),
                content=ft.Text(
                    f"Старт матча через {countdown_sec} с...",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                    color=COLOR_DARK if False else ft.Colors.WHITE,
                ),
            )
        )
        if is_creator:
            footer_controls.append(
                text_button("Отменить запуск", on_click=lambda _: send_ws({"type": "cancel_start"}))
            )
    else:
        if is_creator:
            footer_controls.append(
                primary_button("Запустить матч", on_click=lambda _: send_ws({"type": "start_match"}))
            )
        footer_controls.append(
            text_button("Выйти из лобби", on_click=lambda e: page.run_task(leave_and_exit, e))
        )

    return wrap_screen(
        width=760,
        body_controls=[
            info_header_card,
            ft.Text("Участники", size=18, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
            roster_section,
            ft.Container(
                padding=ft.Padding.only(top=6),
                content=ft.Row(
                    spacing=18,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=footer_controls,
                ),
            ),
            *([message_banner(error_text)] if error_text else []),
        ],
    )
