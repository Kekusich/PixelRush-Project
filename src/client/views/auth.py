import flet as ft

DARK = "#562747"
DARK_HOVER = "#8F3858"
TEXT_SECONDARY = "#6B2A4E"
CARD_BACKGROUND = "#FFC59E"

def create_auth_page(page: ft.Page, mode="login"):
    def navigate(route: str):
        page.navigate(route)

    is_login = (mode == "login")
    is_register = (mode == "register")
    is_forgot = (mode == "forgot")

    title_text = "Вход" if is_login else ("Регистрация" if is_register else "Восстановление пароля")
    btn_text = "Войти" if is_login else ("Зарегистрироваться" if is_register else "Отправить ссылку")

    form_fields = []
    
    def create_input_field(label, is_password=False, hint=""):
        return ft.Column([
            ft.Text(label, size=14, weight=ft.FontWeight.W_500, color=DARK),
            ft.Container(
                content=ft.TextField(
                    hint_text=hint,
                    password=is_password,
                    can_reveal_password=is_password,
                    border=ft.InputBorder.NONE,
                    bgcolor="transparent",
                    content_padding=ft.Padding(left=16, right=16, top=12, bottom=12),
                    text_size=15,
                ),
                bgcolor="white",
                border_radius=8,
                height=50,
                width=320,
            )
        ], spacing=6)

    if is_login or is_register or is_forgot:
        form_fields.append(create_input_field("Почта", hint="you@example.com"))

    if is_login or is_register:
        form_fields.append(create_input_field("Пароль", is_password=True))

    if is_register:
        form_fields.append(create_input_field("Повторите пароль", is_password=True))

    if is_login:
        form_fields.append(
            ft.Container(
                content=ft.TextButton(
                    "Забыли пароль?", 
                    style=ft.ButtonStyle(color=TEXT_SECONDARY, padding=0),
                    on_click=lambda e: navigate("/forgot")
                ),
                width=320,
                alignment=ft.Alignment.CENTER_RIGHT
            )
        )

    form_fields.append(
        ft.Container(
            content=ft.Button(
                btn_text,
                bgcolor=DARK,
                color="white",
                style=ft.ButtonStyle(
                    shape=ft.RoundedRectangleBorder(radius=8),
                    padding=0
                ),
                on_click=lambda e: navigate("/" if is_login else "/login")
            ),
            width=320,
            height=50,
        )
    )

    card = ft.Container(
        content=ft.Column(
            form_fields, 
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        ),
        padding=ft.Padding(left=32, right=32, top=32, bottom=32),
        bgcolor=CARD_BACKGROUND,
        border_radius=16,
        width=384, 
        shadow=ft.BoxShadow(blur_radius=24, color="#40562747", offset=ft.Offset(0, 8))
    )

    bottom_link = None
    if is_login:
        bottom_link = ft.TextButton(
            "Ещё нет аккаунта? Регистрация", 
            style=ft.ButtonStyle(color=DARK, text_style=ft.TextStyle(weight=ft.FontWeight.W_600, size=14)),
            on_click=lambda e: navigate("/register")
        )
    elif is_register:
        bottom_link = ft.TextButton(
            "Уже есть аккаунт? Войти", 
            style=ft.ButtonStyle(color=DARK, text_style=ft.TextStyle(weight=ft.FontWeight.W_600, size=14)),
            on_click=lambda e: navigate("/login")
        )
    elif is_forgot:
        bottom_link = ft.TextButton(
            "Вернуться ко входу", 
            style=ft.ButtonStyle(color=DARK, text_style=ft.TextStyle(weight=ft.FontWeight.W_600, size=14)),
            on_click=lambda e: navigate("/login")
        )

    page_content = [
        ft.Text("PixelRush", size=32, weight=ft.FontWeight.W_900, color=DARK),
        ft.Text(title_text, size=15, color=TEXT_SECONDARY),
        ft.Container(height=20),
        card
    ]

    if bottom_link:
        page_content.append(ft.Container(height=12))
        page_content.append(bottom_link)

    return ft.Container(
        content=ft.Column(
            controls=page_content,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0
        ),
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=["#FFC59E", "#FF9F9A", "#E66277"],
            stops=[0.0, 0.4, 1.0]
        )
    )