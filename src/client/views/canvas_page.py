import flet as ft
import flet.canvas as cv

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"
GRID_LINE = "#E8E4E1"

GRID_COLS = 220
GRID_ROWS = 120
BASE_CELL = 10

PALETTE = [
    "#000000", "#FFFFFF", "#E53935", "#FB8C00",
    "#FDD835", "#43A047", "#00ACC1", "#1E88E5",
    "#5E35B1", "#D81B60", "#6D4C41", "#9E9E9E",
    "#EF5350", "#FFA726", "#FFEE58", "#66BB6A",
    "#26C6DA", "#42A5F5", "#7E57C2", "#EC407A",
    "#8D6E63", "#607D8B", "#C62828", "#EF6C00",
]


def create_canvas_page(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    pixels: dict[tuple[int, int], str] = {}
    selected_tool = "brush"
    selected_color = PALETTE[0]
    zoom_percent = 100

    tool_buttons: dict[str, ft.Container] = {}
    color_tiles: dict[str, ft.Container] = {}
    zoom_label = ft.Text(
        "100%",
        size=11,
        weight=ft.FontWeight.W_600,
        color=DARK,
    )

    def cell_size() -> float:
        return BASE_CELL * (zoom_percent / 100.0)

    def build_shapes(cs: float) -> list[cv.Shape]:
        total_w = GRID_COLS * cs
        total_h = GRID_ROWS * cs

        shapes: list[cv.Shape] = [
            cv.Rect(
                x=0,
                y=0,
                width=total_w,
                height=total_h,
                paint=ft.Paint(color="white"),
            )
        ]

        for (gx, gy), col in pixels.items():
            shapes.append(
                cv.Rect(
                    x=gx * cs,
                    y=gy * cs,
                    width=cs,
                    height=cs,
                    paint=ft.Paint(color=col),
                )
            )

        if cs >= 5:
            grid_paint = ft.Paint(color=GRID_LINE, stroke_width=1)
            for x in range(1, GRID_COLS):
                px = x * cs
                shapes.append(
                    cv.Line(x1=px, y1=0, x2=px, y2=total_h, paint=grid_paint)
                )
            for y in range(1, GRID_ROWS):
                py = y * cs
                shapes.append(
                    cv.Line(x1=0, y1=py, x2=total_w, y2=py, paint=grid_paint)
                )

        return shapes

    initial_cs = cell_size()
    canvas = cv.Canvas(
        width=GRID_COLS * initial_cs,
        height=GRID_ROWS * initial_cs,
        shapes=build_shapes(initial_cs),
    )

    def redraw_canvas():
        cs = cell_size()
        canvas.width = GRID_COLS * cs
        canvas.height = GRID_ROWS * cs
        canvas.shapes.clear()
        canvas.shapes.extend(build_shapes(cs))
        page.update()

    def refresh_palette_ui():
        for col, tile in color_tiles.items():
            is_selected = col == selected_color
            tile.border = (
                ft.Border.all(2, DARK)
                if is_selected
                else ft.Border.all(1, "#22000000")
            )
        page.update()

    def refresh_tools_ui():
        for mode, btn in tool_buttons.items():
            active = mode == selected_tool
            btn.bgcolor = DARK if active else CARD_BACKGROUND
            row: ft.Row = btn.content
            icon_ctrl: ft.Icon = row.controls[0]
            text_ctrl: ft.Text = row.controls[1]
            icon_ctrl.color = "white" if active else DARK
            text_ctrl.color = "white" if active else DARK
        page.update()

    def set_tool(mode: str):
        nonlocal selected_tool
        selected_tool = mode
        refresh_tools_ui()

    def set_color(col: str):
        nonlocal selected_tool, selected_color
        selected_color = col
        if selected_tool == "eyedropper":
            selected_tool = "brush"
            refresh_tools_ui()
        refresh_palette_ui()

    def handle_pointer(local_x: float | None, local_y: float | None):
        nonlocal selected_color, selected_tool
        if local_x is None or local_y is None:
            return
        cs = cell_size()
        gx = int(local_x // cs)
        gy = int(local_y // cs)
        if not (0 <= gx < GRID_COLS and 0 <= gy < GRID_ROWS):
            return

        if selected_tool == "eyedropper":
            picked = pixels.get((gx, gy), "#FFFFFF")
            selected_color = picked
            selected_tool = "brush"
            refresh_palette_ui()
            refresh_tools_ui()
        else:
            pixels[(gx, gy)] = selected_color
            redraw_canvas()

    def change_zoom(delta: int):
        nonlocal zoom_percent
        zoom_percent = max(50, min(200, zoom_percent + delta))
        zoom_label.value = f"{zoom_percent}%"
        redraw_canvas()

    def make_tool_button(mode: str, label: str, icon) -> ft.Container:
        active = mode == selected_tool
        btn = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(
                        icon,
                        size=15,
                        color="white" if active else DARK,
                    ),
                    ft.Text(
                        label,
                        size=13,
                        weight=ft.FontWeight.W_600,
                        color="white" if active else DARK,
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=124,
            height=36,
            padding=ft.Padding(left=12, right=12, top=0, bottom=0),
            bgcolor=DARK if active else CARD_BACKGROUND,
            border_radius=6,
            on_click=lambda e, m=mode: set_tool(m),
            ink=True,
        )
        tool_buttons[mode] = btn
        return btn

    palette_rows = []
    for r in range(0, len(PALETTE), 4):
        row_tiles = []
        for col in PALETTE[r : r + 4]:
            is_selected = col == selected_color
            tile = ft.Container(
                width=26,
                height=26,
                bgcolor=col,
                border_radius=4,
                border=(
                    ft.Border.all(2, DARK)
                    if is_selected
                    else ft.Border.all(1, "#22000000")
                ),
                on_click=lambda e, c=col: set_color(c),
                ink=True,
            )
            color_tiles[col] = tile
            row_tiles.append(tile)
        palette_rows.append(ft.Row(controls=row_tiles, spacing=6))

    right_panel = ft.Container(
        content=ft.Column(
            controls=[
                ft.Text(
                    "ИНСТРУМЕНТЫ",
                    size=10,
                    weight=ft.FontWeight.W_700,
                    color=TEXT_SECONDARY,
                ),
                make_tool_button("brush", "Кисть", ft.Icons.BRUSH),
                make_tool_button("eyedropper", "Пипетка", ft.Icons.COLORIZE),
                ft.Container(height=4),
                ft.Text(
                    "ЦВЕТА",
                    size=10,
                    weight=ft.FontWeight.W_700,
                    color=TEXT_SECONDARY,
                ),
                ft.Column(controls=palette_rows, spacing=6),
            ],
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=12,
    )

    zoom_controls = ft.Row(
        controls=[
            ft.Container(
                content=ft.Icon(ft.Icons.ADD, size=15, color="white"),
                width=28,
                height=28,
                bgcolor=DARK,
                border_radius=6,
                alignment=ft.Alignment.CENTER,
                on_click=lambda e: change_zoom(25),
                ink=True,
            ),
            ft.Container(
                content=ft.Icon(ft.Icons.REMOVE, size=15, color="white"),
                width=28,
                height=28,
                bgcolor=DARK,
                border_radius=6,
                alignment=ft.Alignment.CENTER,
                on_click=lambda e: change_zoom(-25),
                ink=True,
            ),
            ft.Container(
                content=zoom_label,
                height=28,
                padding=ft.Padding(left=10, right=10, top=0, bottom=0),
                bgcolor=CARD_BACKGROUND,
                border_radius=6,
                alignment=ft.Alignment.CENTER,
            ),
        ],
        spacing=6,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    gesture_canvas = ft.GestureDetector(
        content=canvas,
        on_tap_down=lambda e: handle_pointer(e.local_x, e.local_y),
        on_pan_start=lambda e: handle_pointer(e.local_x, e.local_y),
        on_pan_update=lambda e: handle_pointer(e.local_x, e.local_y),
    )

    board_scroll = ft.Container(
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[gesture_canvas],
                    scroll=ft.ScrollMode.AUTO,
                )
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        ),
        expand=True,
        bgcolor="white",
    )

    top_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text(
                    "PixelRush",
                    size=24,
                    weight=ft.FontWeight.W_800,
                    color=DARK,
                ),
                ft.Button(
                    "На главную",
                    bgcolor=DARK,
                    color="white",
                    height=38,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=6),
                        padding=ft.Padding(left=16, right=16, top=0, bottom=0),
                        text_style=ft.TextStyle(
                            size=13,
                            weight=ft.FontWeight.W_600,
                        ),
                    ),
                    on_click=lambda e: navigate("/"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(left=20, right=20, top=10, bottom=10),
        bgcolor="white",
        border=ft.Border(bottom=ft.BorderSide(1, GRID_LINE)),
    )

    workspace = ft.Row(
        controls=[
            ft.Container(
                content=ft.Stack(
                    controls=[
                        board_scroll,
                        ft.Container(
                            content=zoom_controls,
                            alignment=ft.Alignment.BOTTOM_LEFT,
                            padding=12,
                        ),
                    ],
                    expand=True,
                ),
                expand=True,
            ),
            right_panel,
        ],
        spacing=0,
        expand=True,
    )

    return ft.Container(
        content=ft.Column(
            controls=[top_bar, workspace],
            spacing=0,
            expand=True,
        ),
        expand=True,
        bgcolor="white",
    )