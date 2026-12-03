import asyncio
import base64
import math
import struct
import zlib

import flet as ft

from client.api_client import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    COLOR_SURFACE,
    COLOR_SUCCESS,
    PAGE_GRADIENT,
    message_banner,
    nav_button,
)
from client.ws_client import CONNECTING, OFFLINE, ONLINE, WsClient
from shared.board import BOARD_HEIGHT, BOARD_WIDTH

CELL_MIN = 2.0
CELL_MAX = 40.0
CELL_DEFAULT = 6.0
PNG_INTERVAL_SECONDS = 0.1
BOARD_MARGIN = 60.0
VIEWPORT_DEFAULT = (900.0, 600.0)

CONN_LABELS = {
    CONNECTING: ("Подключение…", "#c77700"),
    ONLINE: ("Онлайн", COLOR_SUCCESS),
    OFFLINE: ("Нет сети", COLOR_ERROR),
}

SECTION_LABEL_SPACING = 1.2
TOOLS_WIDTH = 176


def _hex_rgba(color: str) -> bytes:
    return bytes.fromhex(color.lstrip("#")) + b"\xff"


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _board_png_base64(board: bytearray, palette_rgb: list[bytes], width: int, height: int) -> str:
    rows = [
        b"\x00" + b"".join(palette_rgb[board[y * width + x]] for x in range(width))
        for y in range(height)
    ]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(b"".join(rows), 6))
        + _png_chunk(b"IEND", b"")
    )
    return base64.b64encode(png).decode("ascii")


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def connection_badge(state: str) -> ft.Container:
    label, color = CONN_LABELS.get(state, CONN_LABELS[OFFLINE])
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.CIRCLE, size=10, color=color),
                ft.Text(label, size=13, weight=ft.FontWeight.W_600, color=COLOR_DARK),
            ],
            spacing=6,
        ),
        bgcolor=COLOR_SURFACE,
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
    )


def section_label(text: str) -> ft.Text:
    return ft.Text(
        text.upper(),
        size=11,
        weight=ft.FontWeight.W_700,
        color=COLOR_LIGHT_DARK,
        style=ft.TextStyle(letter_spacing=SECTION_LABEL_SPACING),
    )


def tool_button(label: str, icon: str, active: bool, on_click) -> ft.Container:
    fg = ft.Colors.WHITE if active else COLOR_DARK
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(icon, size=18, color=fg),
                ft.Text(label, size=14, weight=ft.FontWeight.W_600, color=fg),
            ],
            spacing=8,
        ),
        bgcolor=COLOR_DARK if active else COLOR_SURFACE,
        border_radius=10,
        padding=ft.Padding.symmetric(horizontal=14, vertical=11),
        on_click=on_click,
        ink=True,
    )


def zoom_button(icon: str, tooltip: str, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Icon(icon, size=20, color=ft.Colors.WHITE),
        width=44,
        height=44,
        bgcolor=COLOR_DARK,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        tooltip=tooltip,
        on_click=on_click,
        ink=True,
        shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.15, ft.Colors.BLACK)),
    )


def zoom_value_badge(text: str, icon: str = None) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                *([ft.Icon(icon, size=16, color=COLOR_DARK)] if icon else []),
                ft.Text(text, size=13, weight=ft.FontWeight.W_700, color=COLOR_DARK),
            ],
            spacing=6,
        ),
        height=44,
        bgcolor=COLOR_SURFACE,
        border_radius=12,
        padding=ft.Padding.symmetric(horizontal=12, vertical=0),
        alignment=ft.Alignment.CENTER,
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
    png, set_png = ft.use_state(None)
    hover, set_hover = ft.use_state(None)
    error, set_error = ft.use_state(None)

    board_ref = ft.use_ref(bytearray(BOARD_WIDTH * BOARD_HEIGHT))
    shared_ref = ft.use_ref(
        {
            "viewport": VIEWPORT_DEFAULT,
            "palette": [],
            "palette_rgb": [],
            "cooldown_seconds": 5,
            "dirty": False,
            "centered": False,
            "ws": None,
            "render_task": None,
            "cooldown_task": None,
        }
    )
    shared = shared_ref.current

    def clamp_offset(ox: float, oy: float, cell_value: float) -> tuple[float, float]:
        board_w = BOARD_WIDTH * cell_value
        board_h = BOARD_HEIGHT * cell_value
        vw, vh = shared["viewport"]
        return (
            _clamp(ox, BOARD_MARGIN - board_w, vw - BOARD_MARGIN),
            _clamp(oy, BOARD_MARGIN - board_h, vh - BOARD_MARGIN),
        )

    def center_board(cell_value: float) -> None:
        vw, vh = shared["viewport"]
        set_offset(
            clamp_offset((vw - BOARD_WIDTH * cell_value) / 2, (vh - BOARD_HEIGHT * cell_value) / 2, cell_value)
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
            shared["dirty"] = True
            if not shared["centered"]:
                shared["centered"] = True
                center_board(cell)
            set_ready(True)
        elif msg_type == "pixel_placed":
            x, y, color = data["x"], data["y"], data["color"]
            index = shared["palette"].index(color) if shared["palette"] else 0
            board_ref.current[y * BOARD_WIDTH + x] = index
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
            if shared["dirty"] and shared["palette_rgb"]:
                shared["dirty"] = False
                set_png(_board_png_base64(board_ref.current, shared["palette_rgb"], BOARD_WIDTH, BOARD_HEIGHT))
            await asyncio.sleep(PNG_INTERVAL_SECONDS)

    async def mount() -> None:
        def on_resized(e: ft.PageResizeEvent) -> None:
            shared["viewport"] = (float(e.width), float(e.height))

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

    def board_cell(local_x: float, local_y: float) -> tuple[int, int] | None:
        ox, oy = offset
        x = math.floor((local_x - ox) / cell)
        y = math.floor((local_y - oy) / cell)
        if 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT:
            return x, y
        return None

    def zoom_at(px: float, py: float, factor: float) -> None:
        new_cell = _clamp(cell * factor, CELL_MIN, CELL_MAX)
        if new_cell == cell:
            return
        ratio = new_cell / cell
        ox, oy = offset
        set_offset(clamp_offset(px - (px - ox) * ratio, py - (py - oy) * ratio, new_cell))
        set_cell(new_cell)

    def pan_by(dx: float, dy: float) -> None:
        ox, oy = offset
        set_offset(clamp_offset(ox + dx, oy + dy, cell))

    def on_scroll(e: ft.ScrollEvent) -> None:
        zoom_at(e.local_position.x, e.local_position.y, 1.1 if e.scroll_delta.dy < 0 else 1 / 1.1)

    def on_scale_update(e: ft.ScaleUpdateEvent) -> None:
        if e.pointer_count >= 2:
            zoom_at(e.local_focal_point.x, e.local_focal_point.y, e.scale)
        elif e.pointer_count == 1:
            pan_by(e.focal_point_delta.x, e.focal_point_delta.y)
        elif abs(e.scale - 1.0) > 1e-3:
            zoom_at(e.local_focal_point.x, e.local_focal_point.y, e.scale)
        else:
            pan_by(e.focal_point_delta.x, e.focal_point_delta.y)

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

    def on_hover(e: ft.PointerEvent) -> None:
        set_hover(board_cell(e.local_position.x, e.local_position.y))

    def swatch(index: int) -> ft.Container:
        selected = index == color_idx
        return ft.Container(
            width=44,
            height=44,
            bgcolor=shared["palette"][index] if shared["palette"] else "#ffffff",
            border_radius=6,
            border=(
                ft.Border.all(3, COLOR_DARK)
                if selected
                else ft.Border.all(1, ft.Colors.with_opacity(0.18, COLOR_DARK))
            ),
            on_click=lambda _: (set_color_idx(index), set_pipette(False)),
            ink=True,
            shadow=ft.BoxShadow(blur_radius=3, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
        )

    board_px = BOARD_WIDTH * cell
    zoom_pct = round(cell / CELL_DEFAULT * 100)

    board_children = []
    if ready and png:
        board_children.append(
            ft.Image(
                src=f"data:image/png;base64,{png}",
                width=board_px,
                height=board_px,
                fit=ft.BoxFit.FILL,
                filter_quality=ft.FilterQuality.NONE,
                gapless_playback=True,
                left=offset[0],
                top=offset[1],
            )
        )
        if hover:
            board_children.append(
                ft.Container(
                    left=offset[0] + hover[0] * cell,
                    top=offset[1] + hover[1] * cell,
                    width=cell,
                    height=cell,
                    border=ft.Border.all(1, ft.Colors.with_opacity(0.45, ft.Colors.BLACK)),
                    border_radius=2,
                )
            )

    board_area = ft.GestureDetector(
        content=ft.Container(
            content=ft.Stack(board_children),
            bgcolor=ft.Colors.WHITE,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        ),
        left=0,
        top=0,
        right=0,
        bottom=0,
        mouse_cursor=ft.MouseCursor.MOVE,
        on_scroll=on_scroll,
        on_scale_update=on_scale_update,
        on_tap_down=pick_color if pipette else place_pixel,
        on_hover=on_hover,
        on_exit=lambda _: set_hover(None),
    )

    loading_overlay = None
    if not ready or not png:
        loading_overlay = ft.Container(
            content=ft.Column(
                [
                    ft.ProgressRing(stroke_width=3, width=28, height=28, color=COLOR_DARK) if conn == ONLINE
                    else ft.Icon(ft.Icons.WIFI_OFF, color=COLOR_LIGHT_DARK),
                    ft.Text(
                        "Загружаем холст…" if conn == ONLINE else CONN_LABELS[conn][0],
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
                connection_badge(conn),
                nav_button("На главную", on_click=lambda _: page.navigate("/")),
            ],
            spacing=12,
        ),
        padding=ft.Padding.symmetric(horizontal=24, vertical=16),
        left=0,
        top=0,
        right=0,
    )

    tools_overlay = ft.Container(
        content=ft.Column(
            [
                section_label("Инструменты"),
                tool_button(
                    "Кисть",
                    ft.Icons.BRUSH,
                    not pipette,
                    on_click=lambda _: set_pipette(False),
                ),
                tool_button(
                    "Пипетка",
                    ft.Icons.COLORIZE,
                    pipette,
                    on_click=lambda _: set_pipette(True),
                ),
                ft.Container(height=6),
                section_label("Цвета"),
                ft.Column(
                    [ft.Row([swatch(i * 4 + j) for j in range(4)], spacing=8) for i in range(4)],
                    spacing=8,
                ),
            ],
            spacing=8,
            tight=True,
        ),
        width=TOOLS_WIDTH,
        bgcolor=ft.Colors.with_opacity(0.92, ft.Colors.WHITE),
        border_radius=14,
        padding=ft.Padding.all(14),
        shadow=ft.BoxShadow(blur_radius=16, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
        right=16,
        top=96,
    )

    bottom_controls = []
    if error:
        bottom_controls.append(message_banner(error))
    if cooldown > 0:
        bottom_controls.append(
            zoom_value_badge(f"Кулдаун: {cooldown} с", icon=ft.Icons.HourglassTop)
        )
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
                zoom_value_badge(f"{zoom_pct}%"),
            ],
            spacing=8,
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
