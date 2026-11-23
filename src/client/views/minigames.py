import flet as ft

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"
INPUT_BG = "#FFF3E9"

def _get_bg(content):
    return ft.Container(
        content=content,
        expand=True,
        padding=32,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#FFC59E", "#FF9F9A", "#E66277"],
            stops=[0.0, 0.4, 1.0]
        )
    )

def create_minigames_page(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_800, color=DARK),
                ft.Button(
                    "На главную",
                    bgcolor=DARK,
                    color="white",
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=16, right=16, top=10, bottom=10),
                    ),
                    on_click=lambda e: navigate("/"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        margin=ft.Margin(bottom=32, top=16, left=0, right=0),
        width=960,
    )

    page_head = ft.Row(
        controls=[
            ft.Text("Мини-игры", size=36, weight=ft.FontWeight.W_800, color=DARK),
            ft.Button(
                "Создать лобби",
                bgcolor=DARK,
                color="white",
                width=180,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=ft.Padding(left=24, right=24, top=14, bottom=14),
                ),
                on_click=lambda e: navigate("/minigames/create"),
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        width=960,
    )

    filter_panel = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("Режим:", size=14, color=TEXT_SECONDARY),
                ft.Container(
                    content=ft.Dropdown(
                        options=[ft.dropdown.Option("Все режимы"), ft.dropdown.Option("Коридор"), ft.dropdown.Option("Столкновение")],
                        value="Все режимы",
                        width=160,
                        border=ft.InputBorder.NONE,
                        content_padding=10,
                        text_size=14,
                        color=DARK,
                    ),
                    bgcolor="white",
                    border_radius=8,
                ),
                ft.Text("Формат:", size=14, color=TEXT_SECONDARY),
                ft.Container(
                    content=ft.Dropdown(
                        options=[ft.dropdown.Option("Любой"), ft.dropdown.Option("1x1"), ft.dropdown.Option("2x2")],
                        value="Любой",
                        width=160,
                        border=ft.InputBorder.NONE,
                        content_padding=10,
                        text_size=14,
                        color=DARK,
                    ),
                    bgcolor="white",
                    border_radius=8,
                ),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(left=24, right=24, top=20, bottom=20),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
        width=960,
    )

    lobbies = [
        ("Коридор", "1×1 · 1 / 2 участника"),
        ("Коридор", "2×2 · 3 / 4 участника"),
        ("Столкновение", "2×2 · 4 / 4 участника"),
        ("Столкновение", "1×1 · 2 / 2 участника"),
        ("Коридор", "2×2 · 1 / 4 участника"),
    ]

    lobby_rows = []
    for i, (mode, info) in enumerate(lobbies):
        border_bottom = ft.BorderSide(1, "#26562747") if i < len(lobbies) - 1 else None
        
        row = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(mode, size=18, weight=ft.FontWeight.W_700, color=DARK, expand=True),
                    ft.Text(info, size=15, color=TEXT_SECONDARY),
                    ft.Button(
                        "Войти",
                        bgcolor=DARK,
                        color="white",
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=8),
                            padding=ft.Padding(left=18, right=18, top=10, bottom=10),
                        ),
                        on_click=lambda e: navigate("/lobby"),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=24, right=24, top=20, bottom=20),
            border=ft.Border(bottom=border_bottom) if border_bottom else None,
        )
        lobby_rows.append(row)

    lobby_list = ft.Container(
        content=ft.Column(lobby_rows, spacing=0),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
        width=960,
    )

    main_content = ft.Column(
        controls=[
            header,
            page_head,
            ft.Container(height=24),
            filter_panel,
            ft.Container(height=24),
            lobby_list,
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        width=960,
    )

    return _get_bg(
        ft.Column(
            controls=[main_content],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
        )
    )

def create_lobby_form(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    selected_mode = "clash"
    selected_format = "1v1"

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
                ft.Button(
                    "Назад в лобби",
                    bgcolor=DARK,
                    color="white",
                    width=170,
                    height=48,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=24, right=24, top=0, bottom=0),
                    ),
                    on_click=lambda e: navigate("/minigames"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        margin=ft.Margin(bottom=32, top=16, left=0, right=0),
        width=960,
    )

    def select_mode(e, mode_value):
        nonlocal selected_mode
        selected_mode = mode_value
        update_buttons()

    def select_format(e, format_value):
        nonlocal selected_format
        selected_format = format_value
        update_buttons()

    mode_btns = {}
    format_btns = {}

    def make_btn(text, value, is_mode=True):
        container = ft.Container(
            content=ft.Text(text, size=15, weight=ft.FontWeight.W_600, color=DARK),
            padding=ft.Padding(left=32, right=32, top=14, bottom=14),
            bgcolor=INPUT_BG,
            border_radius=8,
            on_click=lambda e: select_mode(e, value) if is_mode else select_format(e, value),
            ink=True,
        )
        if is_mode:
            mode_btns[value] = container
        else:
            format_btns[value] = container
        return container

    clash_btn = make_btn("Столкновение", "clash", is_mode=True)
    corridor_btn = make_btn("Коридор", "corridor", is_mode=True)
    format_1_btn = make_btn("1×1", "1v1", is_mode=False)
    format_2_btn = make_btn("2×2", "2v2", is_mode=False)

    def update_buttons():
        for val, btn in mode_btns.items():
            if val == selected_mode:
                btn.bgcolor = DARK
                btn.content.color = "white"
            else:
                btn.bgcolor = INPUT_BG
                btn.content.color = DARK
        
        for val, btn in format_btns.items():
            if val == selected_format:
                btn.bgcolor = DARK
                btn.content.color = "white"
            else:
                btn.bgcolor = INPUT_BG
                btn.content.color = DARK
        
        page.update()

    update_buttons()

    form = ft.Container(
        content=ft.Column([
            ft.Column([
                ft.Text("Режим игры", size=15, weight=ft.FontWeight.W_500, color=DARK),
                ft.Row([clash_btn, corridor_btn], spacing=12),
            ], spacing=10),
            
            ft.Column([
                ft.Text("Формат игры", size=15, weight=ft.FontWeight.W_500, color=DARK),
                ft.Row([format_1_btn, format_2_btn], spacing=12),
                ft.Text("1×1 — 2 игрока, 2×2 — 4 игрока", size=13, color=TEXT_SECONDARY)
            ], spacing=10),
            
            ft.Row([
                ft.Button(
                    "Создать новое лобби", 
                    bgcolor=DARK, 
                    color="white", 
                    width=220,
                    height=52, 
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=0),
                    on_click=lambda e: navigate("/lobby")
                ),
                ft.TextButton(
                    "Отмена", 
                    style=ft.ButtonStyle(color=DARK, text_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_600)), 
                    on_click=lambda e: navigate("/minigames")
                )
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=20)
            
        ], spacing=32, horizontal_alignment=ft.CrossAxisAlignment.START),
        padding=32, 
        bgcolor=CARD_BACKGROUND, 
        border_radius=16, 
        width=560,
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
    )

    return _get_bg(
        ft.Column([
            header,
            ft.Text("Создание лобби", size=36, weight=ft.FontWeight.W_900, color=DARK),
            ft.Text("Выбери режим и формат игры", size=16, color=TEXT_SECONDARY),
            form
        ], spacing=16, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    )


def create_lobby_room(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
        margin=ft.Margin(bottom=32, top=16, left=0, right=0),
        width=960,
    )

    lobby_info = ft.Container(
        content=ft.Column([
            ft.Text("Лобби", size=36, weight=ft.FontWeight.W_900, color=DARK),
            ft.Row([
                ft.Text("Режим: ", size=15, color=TEXT_SECONDARY),
                ft.Text("Столкновение", size=15, weight=ft.FontWeight.W_700, color=DARK),
                ft.Container(width=20),
                ft.Text("Формат: ", size=15, color=TEXT_SECONDARY),
                ft.Text("2×2", size=15, weight=ft.FontWeight.W_700, color=DARK),
                ft.Container(width=20),
                ft.Text("Участники: ", size=15, color=TEXT_SECONDARY),
                ft.Text("2 / 4", size=15, weight=ft.FontWeight.W_700, color=DARK),
            ], spacing=4)
        ], spacing=12),
        padding=32, 
        bgcolor=CARD_BACKGROUND, 
        border_radius=16, 
        width=960,
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
    )

    def create_player_row(name, is_empty=False, is_you=False):
        if is_empty:
            name_control = ft.Text(name, size=16, color="#8F3858", italic=True)
            btn = ft.Button(
                "Вступить в команду", 
                bgcolor=DARK, 
                color="white", 
                height=38,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=ft.Padding(left=16, right=16, top=0, bottom=0)),
                on_click=lambda e: None
            )
            trailing = btn
        else:
            name_control = ft.Text(name, size=16, color=DARK)
            if is_you:
                trailing = ft.Text("ты", size=13, weight=ft.FontWeight.BOLD, color=DARK_HOVER)
            else:
                trailing = ft.Container()

        return ft.Container(
            content=ft.Row(
                [name_control, ft.Container(expand=True), trailing],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER
            ),
            padding=ft.Padding(top=16, bottom=16, left=0, right=0),
            border=ft.Border(bottom=ft.BorderSide(1, "#26562747"))
        )

    def create_team_card(title, players_data):
        rows = []
        for i, (name, is_empty, is_you) in enumerate(players_data):
            row = create_player_row(name, is_empty, is_you)
            if i == len(players_data) - 1:
                row.border = None
            rows.append(row)

        return ft.Container(
            content=ft.Column([
                ft.Text(title, size=13, weight=ft.FontWeight.BOLD, color=DARK_HOVER),
                ft.Container(
                    content=ft.Column(rows, spacing=0),
                    margin=ft.Margin(top=12)
                )
            ], spacing=0),
            padding=24,
            bgcolor=CARD_BACKGROUND,
            border_radius=16,
            expand=True,
            shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
        )

    team_a = create_team_card("КОМАНДА ЛАЗУРНЫХ", [
        ("Игрок 1", False, True),
        ("Свободное место", True, False)
    ])
    
    team_b = create_team_card("КОМАНДА РУБИНОВЫХ", [
        ("Игрок 2", False, False),
        ("Свободное место", True, False)
    ])

    teams_row = ft.Row([team_a, team_b], spacing=24, width=960, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

    bottom_buttons = ft.Row([
        ft.Button(
            "Запустить матч", 
            bgcolor=DARK, 
            color="white", 
            width=200,
            height=52,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=0),
            on_click=lambda e: navigate("/match/corridor")
        ),
        ft.TextButton(
            "Вернуться к списку лобби", 
            style=ft.ButtonStyle(color=TEXT_SECONDARY, text_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_500)), 
            on_click=lambda e: navigate("/minigames")
        )
    ], alignment=ft.MainAxisAlignment.START, spacing=24, width=960)


    content = ft.Column([
        header,
        lobby_info,
        ft.Container(height=32),
        ft.Text("Участники", size=24, weight=ft.FontWeight.W_900, color=DARK, width=960),
        ft.Container(height=16),
        teams_row,
        ft.Container(height=32),
        bottom_buttons
    ], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    return _get_bg(
        ft.Column(
            controls=[content],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO
        )
    )