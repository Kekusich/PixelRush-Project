import random
import flet as ft
import flet.canvas as cv

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"

AZURE = "#4A90C2"
AZURE_LIGHT = "#A8CDE6"
AZURE_ZONE = "#D6E8F4"

RUBY = "#B23B52"
RUBY_LIGHT = "#DEA0AC"
RUBY_ZONE = "#F4D6DC"

TRACK_BG = "#E0C3B0"
PAGE_BG = "#D4D4D4"


def _top_bar(left_controls, center_left, center_right, right_controls):
    return ft.Container(
        content=ft.Row(
            controls=[
                ft.Row(
                    controls=left_controls,
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[
                        ft.Text(
                            center_left,
                            size=24,
                            weight=ft.FontWeight.W_800,
                            color=DARK,
                        ),
                        ft.Container(width=64),
                        ft.Text(
                            center_right,
                            size=12,
                            weight=ft.FontWeight.W_700,
                            color=DARK_HOVER,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=right_controls,
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(left=20, right=20, top=10, bottom=10),
        bgcolor=CARD_BACKGROUND,
    )


def create_clash_match(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    size = 40
    cell = 15
    board_px = size * cell

    canvas = cv.Canvas(width=board_px, height=board_px)
    canvas.shapes.append(
        cv.Rect(
            x=0,
            y=0,
            width=board_px,
            height=board_px,
            paint=ft.Paint(color="white"),
        )
    )

    def draw_cell(x: int, y: int, color: str):
        canvas.shapes.append(
            cv.Rect(
                x=x * cell,
                y=y * cell,
                width=cell,
                height=cell,
                paint=ft.Paint(color=color),
            )
        )

    def is_base(x: int, y: int) -> bool:
        return (
            (2 <= x < 6 and 2 <= y < 6)
            or (size - 6 <= x < size - 2 and size - 6 <= y < size - 2)
            or (size - 6 <= x < size - 2 and 2 <= y < 6)
            or (2 <= x < 6 and size - 6 <= y < size - 2)
        )

    for y in range(2, 6):
        for x in range(2, 6):
            draw_cell(x, y, AZURE)
    for y in range(size - 6, size - 2):
        for x in range(size - 6, size - 2):
            draw_cell(x, y, AZURE)

    for y in range(2, 6):
        for x in range(size - 6, size - 2):
            draw_cell(x, y, RUBY)
    for y in range(size - 6, size - 2):
        for x in range(2, 6):
            draw_cell(x, y, RUBY)

    rng = random.Random(42)
    cluster_centers = [
        (4, 4, AZURE_LIGHT),
        (size - 4, size - 4, AZURE_LIGHT),
        (size - 4, 4, RUBY_LIGHT),
        (4, size - 4, RUBY_LIGHT),
    ]
    for cx, cy, col in cluster_centers:
        for _ in range(28):
            dx = int(rng.gauss(0, 2.4))
            dy = int(rng.gauss(0, 2.4))
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < size and 0 <= ny < size and not is_base(nx, ny):
                draw_cell(nx, ny, col)

    lightning_spots = [(15, 7), (24, 12)]
    for gx, gy in lightning_spots:
        cx = gx * cell + cell / 2
        cy = gy * cell + cell / 2
        r = cell * 0.42
        canvas.shapes.append(
            cv.Circle(x=cx, y=cy, radius=r, paint=ft.Paint(color="#FFF7D6"))
        )
        canvas.shapes.append(
            cv.Circle(
                x=cx,
                y=cy,
                radius=r,
                paint=ft.Paint(
                    color=DARK,
                    style=ft.PaintingStyle.STROKE,
                    stroke_width=1.2,
                ),
            )
        )
        canvas.shapes.append(
            cv.Line(
                x1=cx + 2,
                y1=cy - r * 0.55,
                x2=cx - 2,
                y2=cy + r * 0.55,
                paint=ft.Paint(color="#F5B800", stroke_width=2.2),
            )
        )

    star_spots = [(22, 18), (12, 29)]
    for gx, gy in star_spots:
        cx = gx * cell + cell / 2
        cy = gy * cell + cell / 2
        r = cell * 0.38
        canvas.shapes.append(
            cv.Circle(x=cx, y=cy, radius=r, paint=ft.Paint(color="white"))
        )
        canvas.shapes.append(
            cv.Circle(
                x=cx,
                y=cy,
                radius=r,
                paint=ft.Paint(
                    color=DARK,
                    style=ft.PaintingStyle.STROKE,
                    stroke_width=1.2,
                ),
            )
        )
        canvas.shapes.append(
            cv.Circle(x=cx, y=cy, radius=r * 0.35, paint=ft.Paint(color=DARK))
        )

    azure_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Container(
                    width=34,
                    height=5,
                    bgcolor=AZURE,
                    border_radius=3,
                )
            ],
            spacing=0,
        ),
        width=76,
        height=5,
        bgcolor=TRACK_BG,
        border_radius=3,
    )

    ruby_bar = ft.Container(
        content=ft.Row(
            controls=[
                ft.Container(
                    width=28,
                    height=5,
                    bgcolor=RUBY,
                    border_radius=3,
                )
            ],
            alignment=ft.MainAxisAlignment.END,
            spacing=0,
        ),
        width=76,
        height=5,
        bgcolor=TRACK_BG,
        border_radius=3,
    )

    top_panel = _top_bar(
        left_controls=[
            ft.Text("Команда лазурных", size=13, color=DARK),
            ft.Text("34%", size=15, weight=ft.FontWeight.W_800, color=DARK),
            azure_bar,
        ],
        center_left="03:42",
        center_right="СТОЛКНОВЕНИЕ · 2×2",
        right_controls=[
            ruby_bar,
            ft.Text("28%", size=15, weight=ft.FontWeight.W_800, color=DARK),
            ft.Text("Команда рубиновых", size=13, color=DARK),
        ],
    )

    game_area = ft.Container(
        content=canvas,
        width=board_px + 4,
        height=board_px + 4,
        border=ft.Border.all(2, DARK),
        bgcolor="white",
    )

    debug_btns = ft.Column(
        controls=[
            ft.Button(
                "Поражение",
                bgcolor=RUBY,
                color="white",
                width=116,
                height=34,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=6),
                    padding=0,
                ),
                on_click=lambda e: navigate("/match/defeat"),
            ),
            ft.Button(
                "Победа",
                bgcolor=AZURE,
                color="white",
                width=116,
                height=34,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=6),
                    padding=0,
                ),
                on_click=lambda e: navigate("/match/win"),
            ),
        ],
        spacing=8,
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                top_panel,
                ft.Container(
                    content=ft.Stack(
                        controls=[
                            ft.Container(
                                content=game_area,
                                alignment=ft.Alignment.CENTER,
                                expand=True,
                            ),
                            ft.Container(
                                content=debug_btns,
                                alignment=ft.Alignment.BOTTOM_RIGHT,
                                padding=20,
                            ),
                        ],
                        expand=True,
                    ),
                    expand=True,
                ),
            ],
            spacing=0,
            expand=True,
        ),
        expand=True,
        bgcolor=PAGE_BG,
    )


def create_corridor_match(page: ft.Page):
    cols = 9
    rows = 11
    cell = 42
    board_w = cols * cell
    board_h = rows * cell

    canvas = cv.Canvas(width=board_w, height=board_h)

    for y in range(rows):
        for x in range(cols):
            bg = "white"
            if y == 0:
                bg = RUBY_ZONE
            elif y == rows - 1:
                bg = AZURE_ZONE

            canvas.shapes.append(
                cv.Rect(
                    x=x * cell,
                    y=y * cell,
                    width=cell,
                    height=cell,
                    paint=ft.Paint(color=bg),
                )
            )

    grid_paint = ft.Paint(color="#E8E8E8", stroke_width=1)
    for x in range(1, cols):
        canvas.shapes.append(
            cv.Line(x1=x * cell, y1=0, x2=x * cell, y2=board_h, paint=grid_paint)
        )
    for y in range(1, rows):
        canvas.shapes.append(
            cv.Line(x1=0, y1=y * cell, x2=board_w, y2=y * cell, paint=grid_paint)
        )

    def draw_wall(gx: int, gy: int, orientation: str, color: str):
        thickness = 5
        if orientation == "h":
            canvas.shapes.append(
                cv.Rect(
                    x=gx * cell + 2,
                    y=(gy + 1) * cell - thickness / 2,
                    width=2 * cell - 4,
                    height=thickness,
                    border_radius=2.5,
                    paint=ft.Paint(color=color),
                )
            )
        else:
            canvas.shapes.append(
                cv.Rect(
                    x=(gx + 1) * cell - thickness / 2,
                    y=gy * cell + 2,
                    width=thickness,
                    height=2 * cell - 4,
                    border_radius=2.5,
                    paint=ft.Paint(color=color),
                )
            )

    walls = [
        (2, 1, "v", RUBY),
        (4, 1, "v", RUBY),
        (5, 2, "h", RUBY),
        (0, 3, "h", RUBY),
        (2, 4, "h", AZURE),
        (4, 4, "h", RUBY),
        (5, 7, "v", AZURE),
        (1, 8, "h", AZURE),
    ]
    for w in walls:
        draw_wall(*w)

    def draw_pawn(gx: int, gy: int, color: str):
        canvas.shapes.append(
            cv.Circle(
                x=gx * cell + cell / 2,
                y=gy * cell + cell / 2,
                radius=cell * 0.31,
                paint=ft.Paint(color=color),
            )
        )

    draw_pawn(4, 1, RUBY)
    draw_pawn(4, 9, AZURE)

    def wall_dots(used_count: int, color: str):
        return ft.Row(
            controls=[
                ft.Container(
                    width=8,
                    height=8,
                    bgcolor=color if i < used_count else TRACK_BG,
                    border_radius=2,
                )
                for i in range(10)
            ],
            spacing=3,
        )

    top_panel = _top_bar(
        left_controls=[
            ft.Text("Команда лазурных", size=13, color=DARK),
            wall_dots(7, AZURE),
        ],
        center_left="03:42",
        center_right="КОРИДОР · 1×1",
        right_controls=[
            wall_dots(6, RUBY),
            ft.Text("Команда рубиновых", size=13, color=DARK),
        ],
    )

    game_area = ft.Container(
        content=canvas,
        width=board_w + 4,
        height=board_h + 4,
        border=ft.Border.all(2, DARK),
        bgcolor="white",
    )

    return ft.Container(
        content=ft.Column(
            controls=[
                top_panel,
                ft.Container(
                    content=game_area,
                    expand=True,
                    alignment=ft.Alignment.CENTER,
                    padding=ft.Padding(top=12, bottom=12, left=12, right=12),
                ),
            ],
            spacing=0,
            expand=True,
        ),
        expand=True,
        bgcolor=PAGE_BG,
    )

def create_match_result(page: ft.Page, is_win: bool):
    def navigate(route: str):
        page.navigate(route)

    badge_color = AZURE if is_win else RUBY
    badge_text = "ПОБЕДА" if is_win else "ПОРАЖЕНИЕ"
    title = "Вы победили" if is_win else "Вы проиграли"
    sub = (
        "Команда лазурных закрасила 62% поля и уничтожила обе базы противника."
        if is_win
        else "Команда рубиновых закрасила 58% поля и уничтожила вашу базу."
    )
    percent = "62%" if is_win else "38%"
    duration = "03:42" if is_win else "04:17"

    stats_items = [
        ("Режим", "Столкновение · 2×2"),
        ("Ваша команда", "Команда лазурных"),
        ("Закрашено поля", percent),
        ("Длительность", duration),
    ]

    stats_rows = []
    for idx, (label, val) in enumerate(stats_items):
        stats_rows.append(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Text(label, size=13, color=TEXT_SECONDARY),
                        ft.Text(
                            val,
                            size=13,
                            weight=ft.FontWeight.W_600,
                            color=DARK,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                padding=ft.Padding(top=11, bottom=11, left=0, right=0),
                border=ft.Border(
                    bottom=ft.BorderSide(1, "#26562747")
                )
                if idx < len(stats_items) - 1
                else None,
            )
        )

    card = ft.Container(
        content=ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text(
                        badge_text,
                        color="white",
                        weight=ft.FontWeight.W_700,
                        size=10,
                    ),
                    bgcolor=badge_color,
                    padding=ft.Padding(left=10, right=10, top=4, bottom=4),
                    border_radius=4,
                ),
                ft.Text(
                    title,
                    size=32,
                    weight=ft.FontWeight.W_900,
                    color=DARK,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    sub,
                    size=13,
                    color=TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER,
                    width=310,
                ),
                ft.Container(height=4),
                ft.Column(controls=stats_rows, spacing=0),
                ft.Container(height=8),
                ft.Button(
                    "Вернуться к лобби",
                    bgcolor=DARK,
                    color="white",
                    width=340,
                    height=44,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=6),
                        text_style=ft.TextStyle(
                            size=14,
                            weight=ft.FontWeight.W_600,
                        ),
                    ),
                    on_click=lambda e: navigate("/minigames"),
                ),
                ft.TextButton(
                    "На главную",
                    style=ft.ButtonStyle(
                        color=TEXT_SECONDARY,
                        text_style=ft.TextStyle(size=13),
                    ),
                    on_click=lambda e: navigate("/"),
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
        ),
        padding=ft.Padding(left=32, right=32, top=28, bottom=20),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        width=404,
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#40562747",
            offset=ft.Offset(0, 8),
        ),
    )

    return ft.Container(
        content=ft.Column(
            controls=[card],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment.CENTER,
        expand=True,
        padding=24,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#FFC59E", "#FF9F9A", "#E66277"],
            stops=[0.0, 0.4, 1.0],
        ),
    )