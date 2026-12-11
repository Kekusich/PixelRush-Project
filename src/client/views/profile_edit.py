import base64
from pathlib import Path

import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    PAGE_GRADIENT,
    header,
    message_banner,
    primary_button,
    styled_input,
    surface_panel,
    text_button,
)
from client.views.profile import avatar_circle

MAX_AVATAR_BYTES = 2 * 1024 * 1024
ALLOWED_EXTS: dict[str, str] = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


@ft.component
def EditProfileView():
    page = ft.context.page
    api = get_api()
    user = api.current_user or {}

    nickname, set_nickname = ft.use_state(user.get("nickname", ""))
    pending_file, set_pending_file = ft.use_state(None)
    saving, set_saving = ft.use_state(False)
    error_text, set_error_text = ft.use_state(None)

    async def handle_pick_avatar(_=None):
        set_error_text(None)
        picker = ft.FilePicker()
        page.services.append(picker)
        page.update()
        try:
            files = await picker.pick_files(
                allow_multiple=False,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["png", "jpg", "jpeg"],
                with_data=True,
            )
            if not files:
                return
            picked = files[0]
            ext = Path(picked.name).suffix.lower()
            if ext not in ALLOWED_EXTS:
                set_error_text("Допустимы только изображения PNG или JPG")
                return

            raw_bytes: bytes | None = getattr(picked, "bytes", None)
            if raw_bytes is None and getattr(picked, "path", None):
                raw_bytes = Path(picked.path).read_bytes()

            if not raw_bytes:
                set_error_text("Не удалось прочитать выбранный файл")
                return
            if len(raw_bytes) > MAX_AVATAR_BYTES:
                set_error_text("Размер файла не должен превышать 2 МБ")
                return

            b64 = base64.b64encode(raw_bytes).decode("ascii")
            set_pending_file((picked.name, raw_bytes, ALLOWED_EXTS[ext], b64))
        except Exception as exc:
            set_error_text(humanize_error(exc))
        finally:
            if picker in page.services:
                page.services.remove(picker)

    async def handle_save(_=None):
        if saving:
            return
        clean_nick = nickname.strip()
        if len(clean_nick) < 3 or len(clean_nick) > 24:
            set_error_text("Имя профиля должно содержать от 3 до 24 символов")
            return

        set_saving(True)
        set_error_text(None)
        try:
            if pending_file is not None:
                filename, raw_bytes, content_type, _ = pending_file
                await api.upload_avatar(filename, raw_bytes, content_type)
            if clean_nick != user.get("nickname"):
                await api.update_nickname(clean_nick)
            page.navigate("/profile")
        except Exception as exc:
            set_error_text(humanize_error(exc))
            set_saving(False)

    if pending_file is not None:
        preview_widget = ft.Container(
            width=96,
            height=96,
            border_radius=48,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor=ft.Colors.WHITE,
            content=ft.Image(
                src_base64=pending_file[3],
                width=96,
                height=96,
                fit=ft.BoxFit.COVER,
            ),
        )
    else:
        preview_widget = avatar_circle(user.get("avatar_url"), size=96)

    top_bar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.navigate("/"),
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    return ft.View(
        route="/profile/edit",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[
            ft.Container(
                gradient=PAGE_GRADIENT,
                expand=True,
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row([top_bar], alignment=ft.MainAxisAlignment.CENTER),
                        ft.Container(height=16),
                        ft.Text(
                            "Редактирование профиля",
                            size=30,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_DARK,
                        ),
                        ft.Container(height=20),
                        ft.Container(
                            width=480,
                            content=surface_panel(
                                padding=ft.Padding.symmetric(horizontal=30, vertical=28),
                                radius=18,
                                content=ft.Column(
                                    spacing=22,
                                    controls=[
                                        ft.Row(
                                            spacing=22,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[
                                                preview_widget,
                                                ft.Column(
                                                    spacing=8,
                                                    controls=[
                                                        primary_button(
                                                            "Загрузить аватар профиля",
                                                            on_click=lambda e: page.run_task(handle_pick_avatar, e),
                                                        ),
                                                        ft.Text(
                                                            "PNG или JPG, до 2 МБ",
                                                            size=12,
                                                            color=COLOR_LIGHT_DARK,
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        styled_input(
                                            label="Имя профиля",
                                            value=nickname,
                                            on_change=lambda e: set_nickname(e.control.value),
                                            on_submit=lambda e: page.run_task(handle_save, e),
                                        ),
                                        *([message_banner(error_text)] if error_text else []),
                                        ft.Row(
                                            alignment=ft.MainAxisAlignment.CENTER,
                                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            spacing=16,
                                            controls=[
                                                primary_button(
                                                    "Сохранение..." if saving else "Сохранить",
                                                    on_click=lambda e: page.run_task(handle_save, e),
                                                    disabled=saving,
                                                ),
                                                text_button(
                                                    "Отмена",
                                                    on_click=lambda _: page.navigate("/profile"),
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                            ),
                        ),
                    ],
                ),
            )
        ],
    )