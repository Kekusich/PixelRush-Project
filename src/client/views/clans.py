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

def create_clans_list(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
                ft.Button(
                    "На главную",
                    bgcolor=DARK,
                    color="white",
                    width=170,
                    height=48,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=24, right=24, top=0, bottom=0),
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
            ft.Text("Кланы", size=36, weight=ft.FontWeight.W_900, color=DARK),
            ft.Button(
                "Создать клан",
                bgcolor=DARK,
                color="white",
                width=200,
                height=56,
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=ft.Padding(left=32, right=32, top=0, bottom=0),
                ),
                on_click=lambda e: navigate("/clans/create"),
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        width=960,
    )

    clans_data = [
        ("Клан 1", "Описание клана 1", "12/25 человек(а)"),
        ("Клан 2", "Описание клана 2", "8/25 человек(а)"),
        ("Клан 3", "Описание клана 3", "25/25 человек(а)"),
        ("Клан 4", "Описание клана 4", "3/25 человек(а)"),
        ("Клан 5", "Описание клана 5", "17/25 человек(а)"),
    ]

    rows = []
    for i, (name, desc, members) in enumerate(clans_data):
        border_bottom = ft.BorderSide(1, "#26562747") if i < len(clans_data) - 1 else None
        
        row = ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(name, size=18, weight=ft.FontWeight.W_700, color=DARK, width=200),
                    ft.Text(desc, size=15, color=TEXT_SECONDARY, expand=True),
                    ft.Text(members, size=15, color=TEXT_SECONDARY, width=160, text_align=ft.TextAlign.RIGHT),
                    ft.Button(
                        "Вступить",
                        bgcolor=DARK,
                        color="white",
                        height=44,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=8),
                            padding=ft.Padding(left=20, right=20, top=0, bottom=0),
                        ),
                        on_click=lambda e: navigate("/clan"),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=24, right=24, top=16, bottom=16),
            border=ft.Border(bottom=border_bottom) if border_bottom else None,
        )
        rows.append(row)

    clan_list = ft.Container(
        content=ft.Column(rows, spacing=0),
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
            clan_list,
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

def create_clan_page(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
                ft.Button(
                    "На главную",
                    bgcolor=DARK,
                    color="white",
                    width=170,
                    height=48,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=24, right=24, top=0, bottom=0),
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

    members = ["Игрок 1", "Игрок 2", "Игрок 3", "Игрок 4", "Игрок 5", "Игрок 6"]
    rows = []
    
    for i, m in enumerate(members):
        role = "Глава клана" if i == 0 else ""
        border_bottom = ft.BorderSide(1, "#26562747") if i < len(members) - 1 else None
        
        rows.append(ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(m, size=16, weight=ft.FontWeight.W_500, color=DARK),
                    ft.Text(role, size=12, weight=ft.FontWeight.BOLD, color=DARK_HOVER)
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN
            ),
            padding=ft.Padding(left=24, right=24, top=16, bottom=16),
            border=ft.Border(bottom=border_bottom) if border_bottom else None,
        ))

    content = ft.Column([
        header,
        ft.Container(
            content=ft.Column([
                ft.Text("Клан 1", size=36, weight=ft.FontWeight.W_900, color=DARK),
                ft.Text("Описание клана 1 — здесь будет что-то написано когда-то кем-то зачем-то почему-то.", size=16, color=TEXT_SECONDARY)
            ], spacing=8),
            padding=28, bgcolor=CARD_BACKGROUND, border_radius=16, width=960,
            shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
        ),
        ft.Text("Участники", size=24, weight=ft.FontWeight.W_900, color=DARK, width=960),
        ft.Container(
            content=ft.Column(rows, spacing=0),
            bgcolor=CARD_BACKGROUND, border_radius=16, width=960,
            shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
        ),
        ft.Row([
            ft.Button(
                "Выйти из клана", 
                bgcolor=DARK_HOVER, 
                color="white", 
                width=180,
                height=50,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=0),
                on_click=lambda e: navigate("/clans")
            ),
            ft.TextButton(
                "Вернуться к списку", 
                style=ft.ButtonStyle(color=TEXT_SECONDARY), 
                on_click=lambda e: navigate("/clans")
            )
        ], alignment=ft.MainAxisAlignment.CENTER, spacing=20, width=960)
    ], spacing=24, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    return _get_bg(content)

def create_clan_form(page: ft.Page):
    def navigate(route: str):
        page.navigate(route)

    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
                ft.Button(
                    "Назад к кланам",
                    bgcolor=DARK,
                    color="white",
                    width=170,
                    height=48,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=24, right=24, top=0, bottom=0),
                    ),
                    on_click=lambda e: navigate("/clans"),
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        margin=ft.Margin(bottom=32, top=16, left=0, right=0),
        width=960,
    )

    form = ft.Container(
        content=ft.Column([
            ft.Column([
                ft.Text("Название клана", size=14, weight=ft.FontWeight.W_600, color=DARK),
                ft.TextField(
                    hint_text="Например, Пиксельные Волки", 
                    bgcolor=INPUT_BG, 
                    border_radius=8,
                    border=ft.InputBorder.NONE,
                    content_padding=16,
                    expand=True
                )
            ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            
            ft.Column([
                ft.Text("Описание клана", size=14, weight=ft.FontWeight.W_600, color=DARK),
                ft.TextField(
                    hint_text="Расскажи, чем занимается клан", 
                    multiline=True, 
                    min_lines=4, 
                    bgcolor=INPUT_BG, 
                    border_radius=8,
                    border=ft.InputBorder.NONE,
                    content_padding=16,
                    expand=True
                )
            ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            
            ft.Row([
                ft.Button(
                    "Создать клан", 
                    bgcolor=DARK, 
                    color="white", 
                    width=180,
                    height=50, 
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), padding=0),
                    on_click=lambda e: navigate("/clans")
                ),
                ft.TextButton(
                    "Отмена", 
                    style=ft.ButtonStyle(color=DARK), 
                    on_click=lambda e: navigate("/clans")
                )
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=16)
            
        ], spacing=24, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        padding=32, 
        bgcolor=CARD_BACKGROUND, 
        border_radius=16, 
        width=560,
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8)),
    )

    return _get_bg(
        ft.Column([
            header,
            ft.Text("Создание клана", size=36, weight=ft.FontWeight.W_900, color=DARK),
            form
        ], spacing=32, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    )