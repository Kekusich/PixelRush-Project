import asyncio
import base64
import math
import struct
import zlib

import flet as ft

from client.api_client import get_api
from client.styles import (
    COLOR_CANVAS_BG,
    COLOR_CANVAS_BORDER,
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    color_swatch,
    message_banner,
    nav_button,
    section_label,
    tool_button,
    value_badge,
    zoom_button,
)
from client.ws_client import CONNECTING, ONLINE, WsClient
from shared.board import BOARD_HEIGHT, BOARD_WIDTH

CELL_MIN = 2.0
CELL_MAX = 40.0
CELL_DEFAULT = 6.0
PNG_INTERVAL_SECONDS = 0.1
BOARD_MARGIN = 60.0


_PNG_HEADER = b"\x89PNG\r\n\x1a\n"
_IHDR_DATA = struct.pack(">IIBBBBB", BOARD_WIDTH, BOARD_HEIGHT, 8, 6, 0, 0, 0)
_IHDR_CHUNK = (
    struct.pack(">I", len(_IHDR_DATA))
    + b"IHDR"
    + _IHDR_DATA
    + struct.pack(">I", zlib.crc32(b"IHDR" + _IHDR_DATA) & 0xFFFFFFFF)
)
_IEND_CHUNK = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def _hex_rgba(color: str) -> bytes:
    return bytes.fromhex(color.lstrip("#")) + b"\xff"


def _encode_rows_png_base64(rows: list[bytes]) -> str:
    idat_data = zlib.compress(b"".join(rows), 1)
    idat_chunk = (
        struct.pack(">I", len(idat_data))
        + b"IDAT"
        + idat_data
        + struct.pack(">I", zlib.crc32(b"IDAT" + idat_data) & 0xFFFFFFFF)
    )
    return base64.b64encode(_PNG_HEADER + _IHDR_CHUNK + idat_chunk + _IEND_CHUNK).decode("ascii")


def _build_row(board: bytearray, palette_rgb: list[bytes], y: int) -> bytes:
    start = y * BOARD_WIDTH
    return b"\x00" + b"".join(palette_rgb[board[start + x]] for x in range(BOARD_WIDTH))


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


@ft.component
def BoardImage(bind_updater, board_px: float, offset: tuple[float, float]):
    png, set_png = ft.use_state(None)
    bind_updater(set_png)

    if not png:
        return ft.Container(visible=False)

    return ft.Container(
        content=ft.Image(
            src=f"data:image/png;base64,{png}",
            width=board_px,
            height=board_px,
            fit=ft.BoxFit.FILL,
            filter_quality=ft.FilterQuality.NONE,
            gapless_playback=True,
        ),
        bgcolor=ft.Colors.WHITE,
        left=offset[0] - 2,
        top=offset[1] - 2,
        border=ft.Border.all(2, COLOR_CANVAS_BORDER),
        shadow=ft.BoxShadow(
            blur_radius=18,
            spread_radius=2,
            color=ft.Colors.with_opacity(0.22, ft.Colors.BLACK),
        ),
    )


@ft.component
def HoverOverlay(bind_updater):
    pos, set_pos = ft.use_state(None)
    view, set_view = ft.use_state(((0.0, 0.0), CELL_DEFAULT))

    def sync(new_pos: tuple[int, int] | None, ox: float, oy: float, c: float) -> None:
        set_pos(new_pos)
        set_view(((ox, oy), c))

    bind_updater(sync)

    if pos is None:
        return ft.Container(visible=False)

    (ox, oy), c = view
    return ft.Container(
        left=ox + pos[0] * c,
        top=oy + pos[1] * c,
        width=c,
        height=c,
        border=ft.Border.all(1.5, ft.Colors.with_opacity(0.6, ft.Colors.BLACK)),
        border_radius=2,
        ignore_interactions=True,
    )

@ft.component
def CanvasView():
    page = ft.context.page
    api = get_api()

    ready, set_ready = ft.use_state(False)
    conn, set_conn = ft.use_state(CONNECTING)
    cell, set_cell = ft.use_state(CELL_DEFAULT)
    offset, set_offset = ft.use_state((0.0, 0.0))
    color_idx, set_color_idx = ft.use_state(4)
    pipette, set_pipette = ft.use_state(False)
    cooldown, set_cooldown = ft.use_state(0)
    error, set_error = ft.use_state(None)
    dragging, set_dragging = ft.use_state(False)

    board_ref = ft.use_ref(bytearray(BOARD_WIDTH * BOARD_HEIGHT))
    hover_sync_ref = ft.use_ref(None)
    png_sync_ref = ft.use_ref(None)
    shared_ref = ft.use_ref(
        {
            "viewport": (float(page.width or 0.0), float(page.height or 0.0)),
            "palette": [],
            "palette_rgb": [],
            "rows": [],
            "latest_png": None,
            "cooldown_seconds": 5,
            "dirty": False,
            "centered": False,
            "user_moved": False,
            "dragging": False,
            "offset": (0.0, 0.0),
            "cell": CELL_DEFAULT,
            "ws": None,
            "render_task": None,
            "cooldown_task": None,
        }
    )
    shared = shared_ref.current

    def clamp_offset(ox: float, oy: float, cell_value: float) -> tuple[float, float]:
        vw, vh = shared["viewport"]
        if vw <= 0 or vh <= 0:
            return (ox, oy)
        board_w = BOARD_WIDTH * cell_value
        board_h = BOARD_HEIGHT * cell_value
        return (
            _clamp(ox, BOARD_MARGIN - board_w, vw - BOARD_MARGIN),
            _clamp(oy, BOARD_MARGIN - board_h, vh - BOARD_MARGIN),
        )

    def center_board(cell_value: float) -> None:
        vw, vh = shared["viewport"]
        if vw <= 0 or vh <= 0:
            return
        update_view(
            ((vw - BOARD_WIDTH * cell_value) / 2, (vh - BOARD_HEIGHT * cell_value) / 2),
            cell_value,
        )

    def start_cooldown(seconds: int) -> None:
        if shared.get("cooldown_task") is not None:
            shared["cooldown_task"].cancel()
        loop = asyncio.get_event_loop()
        deadline = loop.time() + seconds

        async def tick() -> None:
            while True:
                left = math.ceil(deadline - loop.time())
                if left <= 0:
                    set_cooldown(0)
                    return
                set_cooldown(left)
                await asyncio.sleep(0.5)

        shared["cooldown_task"] = asyncio.create_task(tick())

    def handle_message(data: dict) -> None:
        msg_type = data.get("type")
        if msg_type == "board_init":
            shared["palette"] = list(data["palette"])
            shared["palette_rgb"] = [_hex_rgba(c) for c in shared["palette"]]
            shared["cooldown_seconds"] = data["cooldown_seconds"]
            board_ref.current = bytearray(data["pixels"])
            shared["rows"] = [
                _build_row(board_ref.current, shared["palette_rgb"], y)
                for y in range(BOARD_HEIGHT)
            ]
            shared["dirty"] = True
            if not shared["centered"]:
                if page.width and page.height:
                    shared["viewport"] = (float(page.width), float(page.height))
                shared["centered"] = True
                center_board(shared["cell"])
            set_ready(True)
        elif msg_type == "pixel_placed":
            x, y, color = data["x"], data["y"], data["color"]
            index = shared["palette"].index(color) if shared["palette"] else 0
            board_ref.current[y * BOARD_WIDTH + x] = index
            if shared["rows"] and shared["palette_rgb"]:
                shared["rows"][y] = _build_row(board_ref.current, shared["palette_rgb"], y)
            shared["dirty"] = True
            if data.get("user", {}).get("user_id") == (api.current_user or {}).get("id"):
                start_cooldown(shared["cooldown_seconds"])
        elif msg_type == "cooldown":
            start_cooldown(data["retry_after"])
            set_error(f"Слишком часто: подождите {data['retry_after']} с")
        elif msg_type == "error":
            set_error(f"Сервер: {data.get('message', 'неизвестная ошибка')}")

    async def render_loop() -> None:
        while True:
            if shared["dirty"] and shared["rows"]:
                shared["dirty"] = False
                encoded = _encode_rows_png_base64(shared["rows"])
                shared["latest_png"] = encoded
                sync = png_sync_ref.current
                if sync is not None:
                    sync(encoded)
            await asyncio.sleep(PNG_INTERVAL_SECONDS)

    async def mount() -> None:
        if not api.token:
            return
        def on_resized(e: ft.PageResizeEvent) -> None:
            shared["viewport"] = (float(e.width), float(e.height))
            if not shared["user_moved"]:
                center_board(shared["cell"])
            else:
                update_view(shared["offset"])

        page.on_resize = on_resized
        ws = WsClient(on_message=handle_message, on_state=set_conn)
        shared["ws"] = ws
        shared["render_task"] = asyncio.create_task(render_loop())
        await ws.connect("canvas", api.token or "")

        async def cleanup() -> None:
            page.on_resize = None
            for key in ("render_task", "cooldown_task"):
                task = shared.get(key)
                if task is not None:
                    task.cancel()
            await ws.close()
            shared["ws"] = None

        return cleanup

    ft.use_effect(mount, [])

    def update_view(new_offset: tuple[float, float], new_cell: float | None = None) -> None:
        c = shared["cell"] if new_cell is None else new_cell
        clamped = clamp_offset(new_offset[0], new_offset[1], c)
        shared["offset"] = clamped
        shared["cell"] = c
        set_offset(clamped)
        if new_cell is not None:
            set_cell(c)
        if shared.get("hover") is not None:
            update_hover(shared["hover"])

    def board_cell(local_x: float, local_y: float) -> tuple[int, int] | None:
        ox, oy = shared["offset"]
        c = shared["cell"]
        x = math.floor((local_x - ox) / c)
        y = math.floor((local_y - oy) / c)
        if 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT:
            return x, y
        return None

    def zoom_at(px: float, py: float, factor: float) -> None:
        shared["user_moved"] = True
        cur_cell = shared["cell"]
        new_cell = _clamp(cur_cell * factor, CELL_MIN, CELL_MAX)
        if new_cell == cur_cell:
            return
        ratio = new_cell / cur_cell
        ox, oy = shared["offset"]
        update_view((px - (px - ox) * ratio, py - (py - oy) * ratio), new_cell)

    def pan_by(dx: float, dy: float) -> None:
        shared["user_moved"] = True
        ox, oy = shared["offset"]
        update_view((ox + dx, oy + dy))

    def on_pan_start(e: ft.DragStartEvent) -> None:
        shared["dragging"] = True
        set_dragging(True)
        update_hover(None)

    def on_pan_update(e: ft.DragUpdateEvent) -> None:
        pan_by(e.local_delta.x, e.local_delta.y)

    def on_pan_end(e: ft.DragEndEvent) -> None:
        shared["dragging"] = False
        set_dragging(False)

    def on_scroll(e: ft.ScrollEvent) -> None:
        zoom_at(e.local_position.x, e.local_position.y, 1.1 if e.scroll_delta.y < 0 else 1 / 1.1)

    def place_pixel(e: ft.TapEvent) -> None:
        if not ready or cooldown > 0 or shared["ws"] is None:
            return
        pos = board_cell(e.local_position.x, e.local_position.y)
        if pos is None:
            return
        set_error(None)
        shared["ws"].send(
            {
                "type": "place_pixel",
                "x": pos[0],
                "y": pos[1],
                "color": shared["palette"][color_idx] if shared["palette"] else "#000000",
            }
        )

    def pick_color(e: ft.TapEvent) -> None:
        pos = board_cell(e.local_position.x, e.local_position.y)
        if pos is None:
            return
        set_color_idx(board_ref.current[pos[1] * BOARD_WIDTH + pos[0]])
        set_pipette(False)
        set_error(None)

    def on_hover(e: ft.HoverEvent) -> None:
        if shared["dragging"]:
            return
        pos = board_cell(e.local_position.x, e.local_position.y)
        if pos != shared.get("hover"):
            update_hover(pos)

    def swatch(index: int) -> ft.Container:
        return color_swatch(
            color=shared["palette"][index] if shared["palette"] else "#ffffff",
            selected=index == color_idx,
            on_click=lambda _: (set_color_idx(index), set_pipette(False)),
        )

    def update_hover(pos: tuple[int, int] | None) -> None:
        shared["hover"] = pos
        sync = hover_sync_ref.current
        if sync is not None:
            ox, oy = shared["offset"]
            sync(pos, ox, oy, shared["cell"])

    def bind_png(fn) -> None:
        png_sync_ref.current = fn
        if shared["latest_png"] is not None:
            fn(shared["latest_png"])

    board_px = BOARD_WIDTH * cell
    zoom_pct = round(cell / CELL_DEFAULT * 100)

    board_children = []
    if ready:
        board_children.append(BoardImage(bind_png, board_px, offset))
        board_children.append(
            HoverOverlay(lambda fn: setattr(hover_sync_ref, "current", fn))
        )

    board_area = ft.GestureDetector(
        content=ft.Container(
            content=ft.Stack(board_children),
            bgcolor=COLOR_CANVAS_BG,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        ),
        left=0,
        top=0,
        right=0,
        bottom=0,
        mouse_cursor=ft.MouseCursor.GRABBING if dragging else ft.MouseCursor.BASIC,
        on_scroll=on_scroll,
        on_pan_start=on_pan_start,
        on_pan_update=on_pan_update,
        on_pan_end=on_pan_end,
        on_tap_down=pick_color if pipette else None,
        on_double_tap_down=None if pipette else place_pixel,
        on_hover=on_hover,
        on_exit=lambda _: update_hover(None),
    )

    loading_overlay = None
    if not ready:
        loading_overlay = ft.Container(
            content=ft.Column(
                [
                    ft.ProgressRing(stroke_width=3, width=28, height=28, color=COLOR_DARK) if conn == ONLINE
                    else ft.Icon(ft.Icons.WIFI_OFF, color=COLOR_LIGHT_DARK),
                    ft.Text(
                        "Загружаем холст…" if conn == ONLINE else "Нет сети",
                        color=COLOR_LIGHT_DARK,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
                tight=True,
            ),
            left=0,
            top=0,
            right=0,
            bottom=0,
            alignment=ft.Alignment.CENTER,
        )

    header_overlay = ft.Container(
        content=ft.Row(
            [
                ft.Text("PixelRush", size=28, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                ft.Container(expand=True),
                ft.Container(
                    content=value_badge(f"Кулдаун: {cooldown} с", icon=ft.Icons.HOURGLASS_TOP),
                    opacity=1.0 if cooldown > 0 else 0.0,
                    scale=1.0 if cooldown > 0 else 0.92,
                    offset=ft.Offset(0, 0) if cooldown > 0 else ft.Offset(0, -0.25),
                    animate_opacity=ft.Animation(240, ft.AnimationCurve.EASE_OUT),
                    animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_BACK),
                    animate_offset=ft.Animation(240, ft.AnimationCurve.EASE_OUT),
                    ignore_interactions=cooldown <= 0,
                ),
                ft.Container(expand=True),
                nav_button("На главную", on_click=lambda _: page.navigate("/")),
            ],
            spacing=12,
            height=44,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=24, vertical=16),
        left=0,
        top=0,
        right=0,
    )

    palette_len = len(shared["palette"]) or 16
    cols = 3
    rows_count = math.ceil(palette_len / cols)
    panel_width = cols * 38 + (cols - 1) * 6

    tools_overlay = ft.Container(
        content=ft.Column(
            [
                section_label("Инструменты"),
                tool_button(
                    "Кисть",
                    ft.Icons.BRUSH,
                    not pipette,
                    on_click=lambda _: set_pipette(False),
                    width=panel_width,
                ),
                tool_button(
                    "Пипетка",
                    ft.Icons.COLORIZE,
                    pipette,
                    on_click=lambda _: set_pipette(True),
                    width=panel_width,
                ),
                ft.Container(height=6),
                section_label("Цвета"),
                ft.Column(
                    [
                        ft.Row(
                            [
                                swatch(r * cols + c)
                                for c in range(cols)
                                if r * cols + c < palette_len
                            ],
                            spacing=6,
                        )
                        for r in range(rows_count)
                    ],
                    spacing=6,
                ),
            ],
            spacing=8,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        right=20,
        top=96,
    )

    bottom_controls = []
    if error:
        bottom_controls.append(message_banner(error))
    bottom_controls.append(
        ft.Row(
            [
                ft.Column(
                    [
                        zoom_button(
                            ft.Icons.ADD,
                            "Приблизить",
                            lambda _: zoom_at(
                                shared["viewport"][0] / 2, shared["viewport"][1] / 2, 1.25
                            ),
                        ),
                        zoom_button(
                            ft.Icons.REMOVE,
                            "Отдалить",
                            lambda _: zoom_at(
                                shared["viewport"][0] / 2, shared["viewport"][1] / 2, 1 / 1.25
                            ),
                        ),
                    ],
                    spacing=8,
                    tight=True,
                ),
                value_badge(
                    f"{zoom_pct}%",
                    tooltip="Сбросить масштаб (100%)",
                    on_click=lambda _: zoom_at(
                        shared["viewport"][0] / 2,
                        shared["viewport"][1] / 2,
                        CELL_DEFAULT / shared["cell"],
                    ),
                ),
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.END,
        ),
    )
    bottom_overlay = ft.Container(
        content=ft.Column(bottom_controls, spacing=8, tight=True),
        left=20,
        bottom=20,
    )

    stack_children = [board_area]
    if loading_overlay is not None:
        stack_children.append(loading_overlay)
    stack_children += [header_overlay, tools_overlay, bottom_overlay]

    if not api.token:
        return ft.View(
            route="/canvas",
            padding=0,
            bgcolor=ft.Colors.TRANSPARENT,
            controls=[
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Нужен вход в аккаунт", size=22, weight=ft.FontWeight.BOLD, color=COLOR_DARK),
                            nav_button("Войти", on_click=lambda _: page.navigate("/auth/login")),
                        ],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        alignment=ft.MainAxisAlignment.CENTER,
                        expand=True,
                    ),
                    gradient=PAGE_GRADIENT,
                    expand=True,
                )
            ],
        )

    return ft.View(
        route="/canvas",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                content=ft.Stack(stack_children),
                gradient=PAGE_GRADIENT,
                expand=True,
            )
        ],
    )
