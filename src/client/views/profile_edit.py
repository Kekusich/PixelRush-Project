import flet as ft

from client.api_client import get_api, humanize_error
from client.styles import (
    COLOR_DARK,
    COLOR_ERROR,
    COLOR_LIGHT_DARK,
    COLOR_SUCCESS,
    PAGE_GRADIENT,
    avatar,
    base_card,
    header,
    message_banner,
    primary_button,
    styled_input,
    text_button,
)

AVATAR_MAX_BYTES = 2 * 1024 * 1024  # до 2 МБ, см. подсказку под кнопкой
ALLOWED_AVATAR_EXTENSIONS = ("png", "jpg", "jpeg")
NICKNAME_MIN_LENGTH = 3   # соответствует Field(min_length=3) в UpdateNicknameRequest
NICKNAME_MAX_LENGTH = 24  # соответствует Field(max_length=24) в UpdateNicknameRequest


@ft.component
def ProfileEditView():
    page = ft.context.page
    api = get_api()

    user, set_user = ft.use_state(api.current_user)
    name, set_name = ft.use_state((api.current_user or {}).get("nickname") or "")
    error_text, set_error = ft.use_state("")
    success_text, set_success = ft.use_state("")
    loading, set_loading = ft.use_state(False)
    uploading, set_uploading = ft.use_state(False)

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    async def load_user():
        if api.token:
            try:
                set_user(await api.refresh_user())
            except Exception as exc:
                set_error(humanize_error(exc))

    # зависимость от api.token: после восстановления сессии эффект перезапустится
    ft.use_effect(load_user, [api.token])

    async def apply_loaded_name():
        if user is not None and not name:
            set_name(user.get("nickname") or user.get("name") or "")

    ft.use_effect(apply_loaded_name, [user])

    # FilePicker is a page service, not a control that belongs in the View.
    # Keep one instance for the lifetime of this component; constructing it on
    # every render would register duplicate services as state changes.
    picker = ft.use_memo(lambda: ft.FilePicker(), [])

    async def handle_pick_avatar(e=None):
        if uploading:
            return
        set_error("")
        set_success("")
        try:
            files = await picker.pick_files(
                dialog_title="Загрузка аватара",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=list(ALLOWED_AVATAR_EXTENSIONS),
                allow_multiple=False,
                with_data=True,
            )
        except Exception as exc:
            set_error(humanize_error(exc))
            return
        if not files:
            return
        picked = files[0]
        extension = picked.name.rsplit(".", 1)[-1].lower() if "." in picked.name else ""
        if extension not in ALLOWED_AVATAR_EXTENSIONS:
            set_error("Поддерживаются только форматы PNG и JPG")
            return
        content = picked.bytes
        if not content and picked.path:
            with open(picked.path, "rb") as fh:
                content = fh.read()
        if not content:
            set_error("Не удалось прочитать выбранный файл")
            return
        if len(content) > AVATAR_MAX_BYTES:
            set_error("Файл больше 2 МБ. Выберите файл поменьше")
            return

        set_uploading(True)
        try:
            await api.upload_avatar(picked.name, content)
            set_success("Аватар обновлён")
            set_user(await api.refresh_user())
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_uploading(False)

    async def handle_save(e=None):
        if loading:
            return
        nickname = name.strip()
        if not nickname:
            set_error("Введите имя профиля")
            return
        if len(nickname) < NICKNAME_MIN_LENGTH or len(nickname) > NICKNAME_MAX_LENGTH:
            set_error("Имя профиля должно быть от 3 до 24 символов")
            return

        set_error("")
        set_success("")
        set_loading(True)
        try:
            await api.update_profile({"nickname": nickname})
            await page.push_route("/profile")
        except Exception as exc:
            set_error(humanize_error(exc))
        finally:
            set_loading(False)

    async def go_profile(e):
        await page.push_route("/profile")

    avatar_block = ft.Row(
        [
            avatar(
                image_src=(user or {}).get("avatar_url") or (user or {}).get("avatar"),
            ),
            ft.Column(
                [
                    primary_button(
                        "Загружаем..." if uploading else "Загрузить аватар профиля",
                        on_click=handle_pick_avatar,
                        disabled=uploading,
                    ),
                    ft.Text(
                        "PNG или JPG, до 2 МБ",
                        size=14,
                        color=COLOR_LIGHT_DARK,
                    ),
                ],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.START,
            ),
        ],
        spacing=24,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    actions = ft.Row(
        [
            primary_button(
                "Сохраняем..." if loading else "Сохранить",
                on_click=handle_save,
                disabled=loading,
            ),
            text_button("Отмена", on_click=go_profile),
        ],
        spacing=16,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    card_content = ft.Column(
        [
            avatar_block,
            styled_input(
                "Имя профиля",
                hint="Как вас видят другие игроки",
                value=name,
                on_change=lambda e: set_name(e.control.value),
                on_submit=handle_save,
            ),
            message_banner(error_text, COLOR_ERROR) if error_text else ft.Container(),
            message_banner(success_text, COLOR_SUCCESS)
            if success_text
            else ft.Container(),
            actions,
        ],
        spacing=24,
    )

    return ft.View(
        route="/profile-edit",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                content=ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Container(
                                    content=header(title="PixelRush"),
                                    padding=ft.Padding.symmetric(
                                        horizontal=40, vertical=24
                                    ),
                                    max_width=1000,
                                )
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                        ft.Container(height=8),
                        ft.Text(
                            "Редактирование профиля",
                            size=36,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_DARK,
                        ),
                        ft.Container(height=24),
                        ft.Row(
                            [base_card(card_content, width=560, padding=ft.Padding.all(28))],
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True,
                ),
                gradient=PAGE_GRADIENT,
                expand=True,
                padding=ft.Padding.all(20),
            )
        ],
    )
