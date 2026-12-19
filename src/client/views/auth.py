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

PASSWORD_MIN_LENGTH = 8   # соответствует Field(min_length=8) в ConfirmEmailRequest
PASSWORD_MAX_LENGTH = 32  # соответствует Field(max_length=32) в ConfirmEmailRequest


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

    email, set_email = ft.use_state("")
    password, set_password = ft.use_state("")
    error_text, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(False)

    async def handle_login(e=None):
        if loading:
            return
        if not email.strip() or not password:
            set_error("Введите почту и пароль")
            return

        set_error("")
        set_loading(True)
        try:
            data = await api.post(
                "/auth/login",
                json={"email": email.strip(), "password": password},
            )
            await api.save_session(data)
            page.navigate("/")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    card_content = ft.Column(
        [
            styled_input(
                "Почта",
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
                            text_button(
                                "Забыли пароль?",
                                on_click=lambda _: page.navigate("/auth/forgot"),
                            ),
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
            ft.Text("Еще нет аккаунта?", color=COLOR_LIGHT_DARK, size=14),
            text_button(
                "Регистрация",
                on_click=lambda _: page.navigate("/auth/register"),
            ),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        spacing=0,
    )

    return auth_layout("/auth/login", "Вход", card_content, bottom_link)


@ft.component
def RegisterView():
    return EmailFlow(reset=False)


@ft.component
def ForgotPasswordView():
    return EmailFlow(reset=True)


@ft.component
def EmailFlow(reset: bool):
    page = ft.context.page
    api = get_api()
    email, set_email = ft.use_state("")
    recipient, set_recipient = ft.use_state("")
    code, set_code = ft.use_state("")
    password, set_password = ft.use_state("")
    repeat, set_repeat = ft.use_state("")
    error, set_error = ft.use_state("")
    loading, set_loading = ft.use_state(False)
    done, set_done = ft.use_state(False)
    notice, set_notice = ft.use_state("")
    route = "/auth/forgot" if reset else "/auth/register"
    title = "Восстановление пароля" if reset else "Регистрация"
    back = text_button("Вернуться ко входу", on_click=lambda _: page.navigate("/auth/login"))

    async def send_code(e=None):
        if loading:
            return
        address = recipient or email.strip()
        if not address:
            set_error("Введите почту")
            return
        set_loading(True)
        set_error("")
        try:
            path = "/auth/forgot-password" if reset else "/auth/register"
            await api.post(path, json={"email": address}, timeout=30)
            set_notice("Запрос отправлен повторно. " if recipient else "")
            set_recipient(address)
            set_code("")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    def change_email(e):
        if not loading:
            set_recipient("")
            set_code("")
            set_password("")
            set_repeat("")
            set_error("")

    async def confirm(e=None):
        if loading:
            return
        value = code.strip()
        if len(value) != 6 or not value.isascii() or not value.isdigit():
            set_error("Введите 6 цифр из письма")
            return
        if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
            set_error(f"Пароль должен содержать от {PASSWORD_MIN_LENGTH} до {PASSWORD_MAX_LENGTH} символов")
            return
        if password != repeat:
            set_error("Пароли не совпадают")
            return
        set_loading(True)
        set_error("")
        try:
            data = await api.post(
                "/auth/reset-password" if reset else "/auth/verify-email",
                json={"email": recipient, "code": value, "password": password},
            )
            if reset:
                set_done(True)
            else:
                await api.save_session(data)
                page.navigate("/")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    if done:
        return auth_layout(route, title, message_banner(
            "Пароль изменён. Войдите с новым паролем.", COLOR_SUCCESS
        ), back)

    if recipient:
        info = (f"Если аккаунт существует, код придёт на {recipient}."
                if reset else f"Код отправлен на {recipient}.")
        fields = [
            ft.Text(f"{notice}{info} Код действует 10 минут.", color=COLOR_DARK),
            styled_input("Код из письма", hint="6 цифр", value=code,
                         on_change=lambda e: set_code(e.control.value)),
            styled_input("Новый пароль" if reset else "Пароль", password=True,
                         hint=f"От {PASSWORD_MIN_LENGTH} до {PASSWORD_MAX_LENGTH} символов",
                         value=password, on_change=lambda e: set_password(e.control.value)),
            styled_input("Повторите пароль", password=True, value=repeat,
                         on_change=lambda e: set_repeat(e.control.value), on_submit=confirm),
        ]
        label = "Сменить пароль" if reset else "Зарегистрироваться"
    else:
        fields = [styled_input("Почта", hint="you@example.com", value=email,
                               on_change=lambda e: set_email(e.control.value), on_submit=send_code)]
        label = "Получить код"
    if error:
        fields.append(message_banner(error, COLOR_ERROR))
    fields.append(primary_button("Подождите…" if loading else label,
                                 on_click=confirm if recipient else send_code, disabled=loading))
    if recipient:
        fields.extend([
            text_button("Отправить код повторно", on_click=send_code),
            text_button("Изменить почту", on_click=change_email),
        ])
    return auth_layout(route, title, ft.Column(fields, spacing=10), back)
