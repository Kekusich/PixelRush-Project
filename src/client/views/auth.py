import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    COLOR_SUCCESS,
    base_card,
    message_banner,
    page_wrapper,
    primary_button,
    styled_input,
    text_button,
)

PASSWORD_MIN_LENGTH = 8   # соответствует Field(min_length=8) в RegisterRequest
PASSWORD_MAX_LENGTH = 32  # соответствует Field(max_length=32) в RegisterRequest


def use_guest_only():
    page = ft.context.page
    api = get_api()

    async def redirect_if_logged_in():
        if api.token:
            await page.push_route("/")

    ft.use_effect(redirect_if_logged_in, [api.token])


def auth_layout(
    route: str,
    subtitle: str,
    card_content: ft.Control,
    bottom_control: ft.Control,
) -> ft.View:
    return ft.View(
        route=route,
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            page_wrapper(
                ft.Column(
                    [
                        ft.Text(
                            "PixelRush",
                            size=36,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_DARK,
                        ),
                        ft.Text(subtitle, color=COLOR_DARK, size=15),
                        ft.Container(height=16),
                        base_card(card_content, width=380),
                        ft.Container(height=8),
                        bottom_control,
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                )
            )
        ],
    )


@ft.component
def LoginView():
    page = ft.context.page
    api = get_api()
    use_guest_only()

    email, set_email = ft.use_state("")
    password, set_password = ft.use_state("")
    error_text, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(False)

    async def handle_login(e=None):
        if loading:
            return
        if not email.strip() or not password:
            set_error("Заполните логин и пароль")
            return

        set_error("")
        set_loading(True)
        try:
            data = await api.post(
                "/auth/login",
                json={"email": email.strip(), "password": password},
            )
            await api.save_session(data)
            await page.push_route("/")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    async def go_forgot(e):
        await page.push_route("/auth/forgot")

    async def go_register(e):
        await page.push_route("/auth/register")

    card_content = ft.Column(
        [
            styled_input(
                "Логин",
                hint="you@example.com",
                value=email,
                on_change=lambda e: set_email(e.control.value),
                on_submit=handle_login,
            ),
            ft.Column(
                [
                    styled_input(
                        "Пароль",
                        password=True,
                        value=password,
                        on_change=lambda e: set_password(e.control.value),
                        on_submit=handle_login,
                    ),
                    ft.Row(
                        [
                            text_button("Забыли пароль?", on_click=go_forgot),
                        ],
                        alignment=ft.MainAxisAlignment.END,
                    ),
                ],
                spacing=2,
            ),
            message_banner(error_text, COLOR_ERROR)
            if error_text
            else ft.Container(),
            ft.Container(height=4),
            primary_button(
                "Входим..." if loading else "Войти",
                on_click=handle_login,
                disabled=loading,
            ),
        ],
        spacing=14,
    )

    bottom_link = ft.Row(
        [
            ft.Text("Ещё нет аккаунта?", color=COLOR_LIGHT_DARK, size=14),
            text_button("Регистрация", on_click=go_register),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=0,
    )

    return auth_layout("/auth/login", "Вход", card_content, bottom_link)


@ft.component
def RegisterView():
    page = ft.context.page
    api = get_api()
    use_guest_only()

    email, set_email = ft.use_state("")
    password, set_password = ft.use_state("")
    confirm_password, set_confirm_password = ft.use_state("")
    error_text, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(False)

    async def handle_register(e=None):
        if loading:
            return
        if not email.strip() or not password or not confirm_password:
            set_error("Заполните все поля")
            return
        if len(password) < PASSWORD_MIN_LENGTH or len(password) > PASSWORD_MAX_LENGTH:
            set_error(
                f"Пароль должен быть от {PASSWORD_MIN_LENGTH} "
                f"до {PASSWORD_MAX_LENGTH} символов"
            )
            return
        if password != confirm_password:
            set_error("Пароли не совпадают")
            return

        set_error("")
        set_loading(True)
        try:
            data = await api.post(
                "/auth/register",
                json={"email": email.strip(), "password": password},
            )
            await api.save_session(data)
            await page.push_route("/")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    async def go_login(e):
        await page.push_route("/auth/login")

    card_content = ft.Column(
        [
            styled_input(
                "Почта",
                hint="you@example.com",
                value=email,
                on_change=lambda e: set_email(e.control.value),
                on_submit=handle_register,
            ),
            styled_input(
                "Пароль",
                password=True,
                hint=f"От {PASSWORD_MIN_LENGTH} до {PASSWORD_MAX_LENGTH} символов",
                value=password,
                on_change=lambda e: set_password(e.control.value),
                on_submit=handle_register,
            ),
            styled_input(
                "Повторите пароль",
                password=True,
                value=confirm_password,
                on_change=lambda e: set_confirm_password(e.control.value),
                on_submit=handle_register,
            ),
            message_banner(error_text, COLOR_ERROR)
            if error_text
            else ft.Container(),
            ft.Container(height=4),
            primary_button(
                "Создаем..." if loading else "Зарегистрироваться",
                on_click=handle_register,
                disabled=loading,
            ),
        ],
        spacing=14,
    )

    bottom_link = ft.Row(
        [
            ft.Text("Уже есть аккаунт?", color=COLOR_LIGHT_DARK, size=14),
            text_button("Войти", on_click=go_login),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=0,
    )

    return auth_layout(
        "/auth/register", "Регистрация", card_content, bottom_link
    )


@ft.component
def ForgotPasswordView():
    page = ft.context.page
    use_guest_only()

    email, set_email = ft.use_state("")
    error_text, set_error = ft.use_state("")
    is_sent, set_sent = ft.use_state(False)

    def handle_reset(e=None):
        if is_sent:
            return
        if not email.strip():
            set_error("Введите почту")
            return

        set_error("")
        set_sent(True)

    async def go_login(e):
        await page.push_route("/auth/login")

    card_content = ft.Column(
        [
            styled_input(
                "Почта",
                hint="you@example.com",
                value=email,
                on_change=lambda e: set_email(e.control.value),
                on_submit=handle_reset,
            ),
            message_banner(error_text, COLOR_ERROR)
            if error_text
            else ft.Container(),
            message_banner(
                "Ссылка для сброса отправлена на почту",
                COLOR_SUCCESS,
            )
            if is_sent
            else ft.Container(),
            ft.Container(height=4),
            primary_button(
                "Отправлено!" if is_sent else "Отправить ссылку",
                on_click=handle_reset,
                disabled=is_sent,
            ),
        ],
        spacing=14,
    )

    bottom_link = text_button("Вернуться ко входу", on_click=go_login)

    return auth_layout(
        "/auth/forgot", "Восстановление пароля", card_content, bottom_link
    )