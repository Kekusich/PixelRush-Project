import asyncio
import time

import flet as ft

from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    compact_button,
    header,
    message_banner,
    surface_panel,
    text_button,
)
from client.ws_client import WsClient
from shared.corridor import (
    BOARD_SIZE,
    WALL_GRID_SIZE,
    Orientation,
    Wall,
    can_place_wall,
    get_valid_pawn_moves,
)
from shared.enums.ws import WsChannel
from shared.schemas.match import CorridorMatchState, CorridorPlayerState

CELL_PX = 42
GAP_PX = 10
STEP_PX = CELL_PX + GAP_PX
WALL_LEN = CELL_PX * 2 + GAP_PX
BOARD_PX = BOARD_SIZE * CELL_PX + WALL_GRID_SIZE * GAP_PX


def _wall_rect(x: int, y: int, orientation: str) -> tuple[int, int, int, int]:
    if orientation == "H":
        return x * STEP_PX, y * STEP_PX + CELL_PX, WALL_LEN, GAP_PX
    return x * STEP_PX + CELL_PX, y * STEP_PX, GAP_PX, WALL_LEN


def _hit_test_wall(px: float, py: float, orient: Orientation) -> tuple[int, int, Orientation] | None:
    if not (0 <= px < BOARD_PX and 0 <= py < BOARD_PX):
        return None
    wx = max(0, min(WALL_GRID_SIZE - 1, int(round((px - CELL_PX) / STEP_PX))))
    wy = max(0, min(WALL_GRID_SIZE - 1, int(round((py - CELL_PX) / STEP_PX))))
    return (wx, wy, orient)


def _build_board(
    match_state: CorridorMatchState,
    me: CorridorPlayerState | None,
    valid_cells: set[tuple[int, int]],
    can_place_walls: bool,
    wall_orient: Orientation,
    hover_wall: tuple[int, int, Orientation] | None,
    can_preview_wall: bool,
    on_hover_wall,
    on_send,
) -> ft.Control:
    my_goal_cells: set[tuple[int, int]] = set()
    if me is not None and me.active:
        if me.seat == 0:
            my_goal_cells = {(x, 0) for x in range(BOARD_SIZE)}
        elif me.seat == 1:
            my_goal_cells = {(x, BOARD_SIZE - 1) for x in range(BOARD_SIZE)}
        elif me.seat == 2:
            my_goal_cells = {(0, y) for y in range(BOARD_SIZE)}
        elif me.seat == 3:
            my_goal_cells = {(BOARD_SIZE - 1, y) for y in range(BOARD_SIZE)}

    layers: list[ft.Control] = []
    for y in range(BOARD_SIZE):
        for x in range(BOARD_SIZE):
            is_valid = (x, y) in valid_cells
            is_my_goal = (x, y) in my_goal_cells and me is not None

            if is_valid:
                cell_bgcolor = ft.Colors.with_opacity(0.22, "#16A34A")
                cell_border = ft.Border.all(2, "#16A34A")
            elif is_my_goal:
                cell_bgcolor = ft.Colors.with_opacity(0.15, me.color)
                cell_border = ft.Border.all(1.5, ft.Colors.with_opacity(0.4, me.color))
            else:
                cell_bgcolor = ft.Colors.WHITE
                cell_border = ft.Border.all(1, ft.Colors.with_opacity(0.12, COLOR_DARK))

            layers.append(
                ft.Container(
                    left=x * STEP_PX,
                    top=y * STEP_PX,
                    width=CELL_PX,
                    height=CELL_PX,
                    bgcolor=cell_bgcolor,
                    border=cell_border,
                    border_radius=8,
                    alignment=ft.Alignment.CENTER,
                    content=(
                        ft.Container(width=12, height=12, border_radius=6, bgcolor="#16A34A")
                        if is_valid
                        else None
                    ),
                    on_click=(
                        (lambda _, cx=x, cy=y: on_send({"type": "move_pawn", "x": cx, "y": cy}))
                        if is_valid
                        else None
                    ),
                )
            )

    for w in match_state.walls:
        left, top, width, height = _wall_rect(w.x, w.y, w.orientation)
        layers.append(
            ft.Container(left=left, top=top, width=width, height=height, bgcolor=COLOR_DARK, border_radius=4)
        )

    if can_place_walls and hover_wall is not None:
        hx, hy, horient = hover_wall
        left, top, width, height = _wall_rect(hx, hy, horient)
        preview_color = "#16A34A" if can_preview_wall else COLOR_ERROR
        layers.append(
            ft.Container(
                left=left,
                top=top,
                width=width,
                height=height,
                bgcolor=ft.Colors.with_opacity(0.65, preview_color),
                border_radius=4,
            )
        )

    pawn_offset = (CELL_PX - 28) // 2
    for p in sorted(match_state.players, key=lambda item: item.seat):
        if not p.active:
            continue
        is_active = (
            match_state.winner_user_id == p.user_id
            if match_state.status == "finished"
            else p.user_id == match_state.current_turn_user_id
        )
        layers.append(
            ft.Container(
                key=f"pawn_{p.seat}",
                left=p.x * STEP_PX + pawn_offset,
                top=p.y * STEP_PX + pawn_offset,
                width=28,
                height=28,
                border_radius=14,
                bgcolor=p.color,
                border=ft.Border.all(3 if is_active else 2, ft.Colors.WHITE),
                animate_position=ft.Animation(240, ft.AnimationCurve.EASE_OUT_CUBIC),
                shadow=ft.BoxShadow(
                    blur_radius=8,
                    color=ft.Colors.with_opacity(0.35, ft.Colors.BLACK),
                    offset=ft.Offset(0, 2),
                ),
            )
        )

    def _is_over_valid_cell(px: float, py: float) -> bool:
        col = int(px // STEP_PX)
        row = int(py // STEP_PX)
        lx = px - col * STEP_PX
        ly = py - row * STEP_PX
        return (col, row) in valid_cells and 0 <= lx < CELL_PX and 0 <= ly < CELL_PX

    def handle_hover(e: ft.HoverEvent):
        if not can_place_walls or e.local_position is None:
            if hover_wall is not None:
                on_hover_wall(None)
            return
        if _is_over_valid_cell(e.local_position.x, e.local_position.y):
            if hover_wall is not None:
                on_hover_wall(None)
            return
        next_target = _hit_test_wall(e.local_position.x, e.local_position.y, wall_orient)
        if next_target is not None and next_target != hover_wall:
            on_hover_wall(next_target)

    def handle_exit(_):
        if hover_wall is not None:
            on_hover_wall(None)

    def handle_tap_up(e: ft.TapEvent):
        if not can_place_walls or e.local_position is None:
            return
        if _is_over_valid_cell(e.local_position.x, e.local_position.y):
            return
        target = _hit_test_wall(e.local_position.x, e.local_position.y, wall_orient)
        if target is not None and can_preview_wall:
            on_send({"type": "place_wall", "x": target[0], "y": target[1], "orientation": target[2]})

    board_stack = ft.Stack(width=BOARD_PX, height=BOARD_PX, controls=layers)
    return surface_panel(
        padding=16,
        radius=18,
        content=ft.GestureDetector(
            content=board_stack,
            on_hover=handle_hover,
            on_exit=handle_exit,
            on_tap_up=handle_tap_up,
        ),
    )


def _player_card(
    p: CorridorPlayerState,
    current_user_id: int | None,
    active_user_id: int,
    winner_user_id: int | None = None,
) -> ft.Control:
    is_winner = winner_user_id is not None and p.user_id == winner_user_id
    is_turn = winner_user_id is None and p.user_id == active_user_id
    highlighted = is_winner or is_turn

    if is_winner:
        status = "Победитель"
    elif not p.active:
        status = "Выбыл"
    elif is_turn:
        status = "Ходит"
    else:
        status = "Ожидает"

    nick = f"{p.nickname}{' (Вы)' if p.user_id == current_user_id else ''}"

    return ft.Container(
        bgcolor=ft.Colors.WHITE if highlighted else ft.Colors.with_opacity(0.65, ft.Colors.WHITE),
        border=ft.Border.all(
            2 if highlighted else 1,
            p.color if highlighted else ft.Colors.with_opacity(0.12, COLOR_DARK),
        ),
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        opacity=0.55 if not p.active else 1.0,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Container(width=16, height=16, border_radius=8, bgcolor=p.color),
                        ft.Column(
                            spacing=2,
                            controls=[
                                ft.Text(nick, size=14, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                                ft.Text(status, size=11, color=COLOR_LIGHT_DARK),
                            ],
                        ),
                    ],
                ),
                ft.Text(f"Стен: {p.walls_left}", size=13, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
            ],
        ),
    )


@ft.component
def MatchCorridorView():
    page = ft.context.page
    api = get_api()
    match_id = page.route.removeprefix("/minigames/match/corridor/").strip("/")

    match_state, set_match_state = ft.use_state(None)
    wall_orient, set_wall_orient = ft.use_state("H")
    hover_wall, set_hover_wall = ft.use_state(None)
    seconds_left, set_seconds_left = ft.use_state(30)
    error_text, set_error_text = ft.use_state(None)
    ws_ref = ft.use_ref(None)
    redirect_task_ref = ft.use_ref(None)

    user_dict = api.current_user or {}
    current_user_id = user_dict.get("user_id") or user_dict.get("id")

    async def on_ws_message(data):
        if not isinstance(data, dict):
            return
        msg_type = data.get("type")
        if msg_type == "match_state":
            state = CorridorMatchState.model_validate(data["match"])
            set_match_state(state)
            set_hover_wall(None)
            set_error_text(None)

            if state.status == "finished" and redirect_task_ref.current is None:
                winner = next((p for p in state.players if p.user_id == state.winner_user_id), None)
                api.last_match_result = {
                    "did_win": state.winner_user_id == current_user_id,
                    "winner_nickname": winner.nickname if winner else None,
                    "win_reason": state.win_reason,
                }
                client = ws_ref.current
                ws_ref.current = None
                if client is not None:
                    page.run_task(client.close)

                async def delayed_redirect():
                    await asyncio.sleep(3.0)
                    page.navigate("/minigames/match/result")

                redirect_task_ref.current = page.run_task(delayed_redirect)
        elif msg_type == "error":
            set_error_text(data.get("message", "Непредвиденная ошибка"))

    async def start_ws():
        client = WsClient(on_message=on_ws_message)
        ws_ref.current = client
        await client.connect(
            WsChannel.MATCH.value,
            token=api.token,
            query_params={"match_id": match_id},
        )

    def mount_effect():
        page.run_task(start_ws)

        def cleanup():
            task = redirect_task_ref.current
            if task is not None and not task.done():
                task.cancel()
            client = ws_ref.current
            ws_ref.current = None
            if client is not None:
                page.run_task(client.close)

        return cleanup

    ft.use_effect(mount_effect, [])

    def timer_effect():
        flag = {"cancelled": False}

        async def tick():
            while not flag["cancelled"]:
                if match_state is not None and match_state.status == "active":
                    set_seconds_left(max(0, int(round(match_state.turn_deadline - time.time()))))
                await asyncio.sleep(0.25)

        page.run_task(tick)
        return lambda: flag.__setitem__("cancelled", True)

    ft.use_effect(timer_effect, [match_state.turn_deadline if match_state else 0])

    def keyboard_effect():
        prev_handler = page.on_keyboard_event

        def on_key(e: ft.KeyboardEvent):
            if (e.key or "").upper() in ("R", "К"):
                set_wall_orient(lambda prev: "V" if prev == "H" else "H")
                set_hover_wall(None)

        page.on_keyboard_event = on_key
        return lambda: setattr(page, "on_keyboard_event", prev_handler)

    ft.use_effect(keyboard_effect, [])

    def send_ws(payload: dict):
        set_error_text(None)
        client = ws_ref.current
        if client is None or not client.send(payload):
            set_error_text("Нет соединения с сервером")

    async def exit_to_lobbies(_=None):
        task = redirect_task_ref.current
        if task is not None and not task.done():
            task.cancel()
        client = ws_ref.current
        ws_ref.current = None
        if client is not None:
            await client.close()
        page.navigate("/minigames")

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.run_task(exit_to_lobbies),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    def wrap_view(body: list[ft.Control]) -> ft.View:
        return ft.View(
            route=f"/minigames/match/corridor/{match_id}",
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
                            ft.Row([ft.Container(content=top_bar, expand=True, alignment=ft.Alignment.CENTER)]),
                            *body,
                        ],
                    ),
                )
            ],
        )

    if match_state is None:
        return wrap_view([
            ft.Container(height=60),
            surface_panel(
                padding=28,
                radius=18,
                content=ft.Column(
                    spacing=16,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        message_banner(error_text) if error_text else ft.ProgressRing(color=COLOR_DARK),
                        text_button("Вернуться к списку лобби", on_click=lambda _: page.navigate("/minigames")),
                    ],
                ),
            ),
        ])

    me = next((p for p in match_state.players if p.user_id == current_user_id), None)
    is_finished = match_state.status == "finished"
    winner = (
        next((p for p in match_state.players if p.user_id == match_state.winner_user_id), None)
        if is_finished
        else None
    )

    is_my_turn = (
        match_state.status == "active"
        and me is not None
        and me.active
        and match_state.current_turn_user_id == current_user_id
    )
    my_walls = me.walls_left if me else 0

    pawns_map = {p.seat: (p.x, p.y) for p in match_state.players if p.active}
    h_walls = {(w.x, w.y) for w in match_state.walls if w.orientation == "H"}
    v_walls = {(w.x, w.y) for w in match_state.walls if w.orientation == "V"}

    valid_cells = (
        get_valid_pawn_moves(me.seat, pawns_map, h_walls, v_walls)
        if (is_my_turn and me is not None)
        else set()
    )
    can_place_walls = is_my_turn and my_walls > 0
    orient_typed: Orientation = "H" if wall_orient == "H" else "V"
    can_preview_wall = (
        can_place_walls
        and hover_wall is not None
        and can_place_wall(Wall(hover_wall[0], hover_wall[1], hover_wall[2]), pawns_map, h_walls, v_walls)
    )

    board_widget = _build_board(
        match_state=match_state,
        me=me,
        valid_cells=valid_cells,
        can_place_walls=can_place_walls,
        wall_orient=orient_typed,
        hover_wall=hover_wall,
        can_preview_wall=can_preview_wall,
        on_hover_wall=set_hover_wall,
        on_send=send_ws,
    )

    if is_finished:
        winner_label = (
            f"Победил {winner.nickname}!"
            if winner is not None
            else "Матч завершен!"
        )
        turn_card_items: list[ft.Control] = [
            ft.Row(
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    *(
                        [ft.Container(width=18, height=18, border_radius=9, bgcolor=winner.color)]
                        if winner is not None
                        else []
                    ),
                    ft.Text(
                        winner_label,
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                    ),
                ],
            ),
            ft.Text(
                match_state.win_reason or "Игра окончена",
                size=13,
                color=COLOR_LIGHT_DARK,
            ),
        ]
    else:
        turn_card_items = [
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(
                        "Ваш ход!" if is_my_turn else "Ход соперника",
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                    ),
                    ft.Container(
                        bgcolor=COLOR_DARK,
                        border_radius=8,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                        content=ft.Text(
                            f"{seconds_left} с",
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.WHITE,
                        ),
                    ),
                ],
            ),
        ]

    if can_place_walls:
        turn_card_items.append(
            ft.Row(
                spacing=8,
                controls=[
                    compact_button(
                        "Горизонтальная",
                        on_click=lambda _: (set_wall_orient("H"), set_hover_wall(None)),
                        disabled=wall_orient == "H",
                    ),
                    compact_button(
                        "Вертикальная",
                        on_click=lambda _: (set_wall_orient("V"), set_hover_wall(None)),
                        disabled=wall_orient == "V",
                    ),
                ],
            )
        )

    sidebar = ft.Container(
        width=400,
        content=ft.Column(
            spacing=14,
            controls=[
                surface_panel(
                    padding=18,
                    radius=16,
                    content=ft.Column(spacing=12, controls=turn_card_items),
                ),
                surface_panel(
                    padding=18,
                    radius=16,
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            ft.Text("Игроки", size=15, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                            *[
                                _player_card(
                                    p,
                                    current_user_id,
                                    match_state.current_turn_user_id,
                                    match_state.winner_user_id,
                                )
                                for p in sorted(match_state.players, key=lambda item: item.seat)
                            ],
                        ],
                    ),
                ),
                *([message_banner(error_text)] if error_text else []),
                *(
                    [
                        ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            controls=[text_button("Сдаться", on_click=lambda _: send_ws({"type": "surrender_match"}))],
                        )
                    ]
                    if not is_finished
                    else []
                ),
            ],
        ),
    )

    return wrap_view([
        ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.START,
            spacing=24,
            wrap=True,
            controls=[board_widget, sidebar],
        )
    ])