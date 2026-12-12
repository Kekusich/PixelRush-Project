import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    CLAN_ACCENT,
    CLAN_DARK,
    CLAN_HINT,
    CLAN_INPUT_BG,
    CLAN_LIGHT,
    CLAN_SURFACE,
    clan_button,
    clan_card,
    clan_input,
    clan_page,
    clan_row_divider,
    clan_topbar,
    message_banner,
)

CLAN_NAME_MAX_LENGTH = 40
CLAN_DESCRIPTION_MAX_LENGTH = 512


def _member_row(member) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Text(
                    member.nickname,
                    size=17,
                    weight=ft.FontWeight.W_500,
                    color=CLAN_DARK,
                ),
                ft.Text(
                    "Глава клана".upper(),
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=CLAN_ACCENT,
                )
                if member.is_owner
                else ft.Container(),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            spacing=20,
        ),
        padding=ft.Padding.symmetric(horizontal=24, vertical=12),
    )


@ft.component
def ClanView():
    page = ft.context.page
    api = get_api()

    clan, set_clan = ft.use_state(None)
    clan_missing, set_clan_missing = ft.use_state(False)
    error_text, set_error_text = ft.use_state(None)

    editing, set_editing = ft.use_state(False)
    edit_name, set_edit_name = ft.use_state("")
    edit_description, set_edit_description = ft.use_state("")
    saving, set_saving = ft.use_state(False)

    transfer_open, set_transfer_open = ft.use_state(False)
    transfer_target, set_transfer_target = ft.use_state(None)
    transferring, set_transferring = ft.use_state(False)

    disband_open, set_disband_open = ft.use_state(False)
    leaving, set_leaving = ft.use_state(False)

    route_clan_id = page.route.removeprefix("/clan/").strip("/")
    try:
        route_clan_id = int(route_clan_id)
    except ValueError:
        route_clan_id = None

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    async def load_clan():
        if route_clan_id is None:
            set_clan_missing(True)
            return
        try:
            set_clan(await api.get_clan(route_clan_id))
        except Exception:
            set_clan_missing(True)

    ft.use_effect(lambda: load_clan(), [route_clan_id])

    async def go_home(e=None):
        page.navigate("/")

    async def go_profile(e=None):
        page.navigate("/profile")

    async def go_clans(e=None):
        page.navigate("/clans")

    topbar = ft.Row(
        [
            clan_topbar(
                right_controls=[
                    clan_button("Личный кабинет", on_click=go_profile),
                    clan_button(
                        "Кланы",
                        on_click=go_clans,
                        bgcolor=CLAN_ACCENT,
                        hover_bgcolor=CLAN_ACCENT,
                    ),
                ],
                on_home=go_home,
            )
        ],
        alignment=ft.MainAxisAlignment.CENTER,
    )

    if not api.token:
        return ft.View(
            route="/clan",
            padding=0,
            bgcolor=ft.Colors.TRANSPARENT,
            controls=[
                ft.Container(
                    content=ft.Column(
                        [ft.ProgressRing()],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                    ),
                    bgcolor=CLAN_SURFACE,
                    expand=True,
                )
            ],
        )

    if clan_missing:
        return clan_page(
            "/clan",
            [
                ft.Container(
                    content=topbar,
                    padding=ft.Padding.only(bottom=24),
                ),
                ft.Column(
                    [
                        ft.Text(
                            "Клан не найден",
                            size=32,
                            weight=ft.FontWeight.W_800,
                            color=CLAN_DARK,
                        ),
                        ft.Text(
                            "Возможно, он был расформирован или ссылка устарела.",
                            size=16,
                            color=CLAN_LIGHT,
                        ),
                        ft.Container(height=12),
                        clan_button(
                            "Вернуться к кланам",
                            on_click=go_clans,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
            ],
        )

    if clan is None:
        return clan_page(
            "/clan",
            [
                ft.Container(content=topbar, padding=ft.Padding.only(bottom=24)),
                ft.ProgressRing(color=CLAN_DARK),
            ],
        )

    is_owner = api.current_user is not None and api.current_user.get("id") == clan.owner_id
    is_member = api.current_user is not None and any(
        m.user_id == api.current_user.get("id") for m in clan.members
    )
    members_except_owner = [m for m in clan.members if not m.is_owner]

    async def start_edit(e=None):
        set_edit_name(clan.name)
        set_edit_description(clan.description)
        set_error_text(None)
        set_editing(True)

    async def handle_save(e=None):
        if saving:
            return
        if not edit_name.strip():
            set_error_text("Введите название клана")
            return
        set_saving(True)
        set_error_text(None)
        try:
            set_clan(await api.update_clan(clan.id, name=edit_name.strip(), description=edit_description.strip()))
            set_editing(False)
        except Exception as exc:
            set_error_text(humanize_error(exc))
        finally:
            set_saving(False)

    async def handle_transfer(e=None):
        if transferring or transfer_target is None:
            return
        set_transferring(True)
        set_error_text(None)
        try:
            set_clan(await api.transfer_clan_ownership(clan.id, transfer_target))
            set_transfer_open(False)
            set_transfer_target(None)
        except Exception as exc:
            set_error_text(humanize_error(exc))
        finally:
            set_transferring(False)

    async def handle_disband(e=None):
        set_error_text(None)
        try:
            await api.disband_clan(clan.id)
            page.navigate("/clans")
        except Exception as exc:
            set_error_text(humanize_error(exc))

    async def handle_leave(e=None):
        if leaving:
            return
        set_leaving(True)
        set_error_text(None)
        try:
            await api.leave_clan()
            page.navigate("/clans")
        except Exception as exc:
            set_error_text(humanize_error(exc))
            set_leaving(False)

    def dropdown_option(nickname: str) -> ft.dropdown.Option:
        return ft.dropdown.Option(nickname)

    if editing:
        clan_header = clan_card(
            ft.Column(
                [
                    ft.Text(
                        "Редактирование клана",
                        size=24,
                        weight=ft.FontWeight.W_800,
                        color=CLAN_DARK,
                    ),
                    clan_input(
                        "Название клана",
                        hint="Например, Пиксельные Волки",
                        value=edit_name,
                        max_length=CLAN_NAME_MAX_LENGTH,
                        on_change=lambda e: set_edit_name(e.control.value),
                        on_submit=handle_save,
                    ),
                    clan_input(
                        "Описание клана",
                        hint="Расскажи, чем занимается клан",
                        multiline=True,
                        value=edit_description,
                        max_length=CLAN_DESCRIPTION_MAX_LENGTH,
                        on_change=lambda e: set_edit_description(e.control.value),
                    ),
                    ft.Row(
                        [
                            clan_button(
                                "Сохранить",
                                on_click=handle_save,
                                padding=ft.Padding.symmetric(horizontal=24, vertical=12),
                            ),
                            clan_button(
                                "Отмена",
                                on_click=lambda e: set_editing(False),
                                bgcolor=CLAN_LIGHT,
                                padding=ft.Padding.symmetric(horizontal=24, vertical=12),
                            ),
                        ],
                        spacing=16,
                    ),
                ],
                spacing=20,
            ),
            max_width=960,
        )
    else:
        clan_header = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        clan.name,
                        size=32,
                        weight=ft.FontWeight.W_800,
                        color=CLAN_DARK,
                    ),
                    ft.Text(
                        clan.description,
                        size=16,
                        color=CLAN_LIGHT,
                    ),
                ],
                spacing=8,
            ),
            width=960,
            bgcolor=CLAN_SURFACE,
            border_radius=16,
            padding=ft.Padding.all(28),
            shadow=ft.BoxShadow(
                blur_radius=24,
                color=ft.Colors.with_opacity(0.25, CLAN_DARK),
                offset=ft.Offset(0, 8),
            ),
        )

    member_list = clan_card(
        ft.Column(
            [
                row
                for i, member in enumerate(clan.members)
                for row in ([clan_row_divider()] if i > 0 else [])
                + [_member_row(member)]
            ],
            spacing=0,
        ),
        max_width=960,
    )

    owner_panel = None
    if is_owner:
        controls_rows = [
            ft.Row(
                [
                    clan_button(
                        "Редактировать информацию",
                        on_click=start_edit,
                        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                    ),
                    clan_button(
                        "Передать владение",
                        on_click=lambda e: set_transfer_open(not transfer_open),
                        bgcolor=CLAN_ACCENT,
                        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                    ),
                    clan_button(
                        "Распустить клан",
                        on_click=lambda e: set_disband_open(not disband_open),
                        bgcolor=CLAN_ACCENT,
                        hover_bgcolor=CLAN_DARK,
                        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
                    ),
                ],
                spacing=16,
                wrap=True,
            ),
        ]

        if transfer_open:
            controls_rows.append(
                ft.Column(
                    [
                        ft.Text(
                            "Передать владение участнику:",
                            size=15,
                            color=CLAN_DARK,
                            weight=ft.FontWeight.W_600,
                        ),
                        ft.Dropdown(
                            value=transfer_target,
                            options=[dropdown_option(m.nickname) for m in members_except_owner],
                            on_select=lambda e: set_transfer_target(e.control.value),
                            width=320,
                            text_size=14,
                            color=CLAN_DARK,
                            bgcolor=CLAN_INPUT_BG,
                            border_color=CLAN_DARK,
                            content_padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        ),
                        ft.Row(
                            [
                                clan_button(
                                    "Передать",
                                    on_click=handle_transfer,
                                    disabled=transfer_target is None,
                                    padding=ft.Padding.symmetric(horizontal=24, vertical=10),
                                ),
                                clan_button(
                                    "Отмена",
                                    on_click=lambda e: (set_transfer_open(False), set_transfer_target(None)),
                                    bgcolor=CLAN_LIGHT,
                                    padding=ft.Padding.symmetric(horizontal=24, vertical=10),
                                ),
                            ],
                            spacing=12,
                        ),
                        *(
                            [ft.Text("Выберите участника из списка", size=13, color=CLAN_HINT)]
                            if transfer_target is None
                            else []
                        ),
                    ],
                    spacing=10,
                )
            )

        if disband_open:
            controls_rows.append(
                ft.Row(
                    [
                        ft.Text(
                            "Клан будет удалён вместе со всеми участниками. Вы уверены?",
                            size=15,
                            color=CLAN_LIGHT,
                        ),
                        clan_button(
                            "Да, распустить",
                            on_click=handle_disband,
                            bgcolor=CLAN_ACCENT,
                            hover_bgcolor=CLAN_DARK,
                            padding=ft.Padding.symmetric(horizontal=20, vertical=10),
                        ),
                        clan_button(
                            "Отмена",
                            on_click=lambda e: set_disband_open(False),
                            padding=ft.Padding.symmetric(horizontal=20, vertical=10),
                        ),
                    ],
                    spacing=16,
                    wrap=True,
                )
            )

        owner_panel = ft.Column(
            [
                ft.Container(
                    content=ft.Text(
                        "Управление кланом",
                        size=22,
                        weight=ft.FontWeight.W_800,
                        color=CLAN_DARK,
                    ),
                    padding=ft.Padding.only(top=24, bottom=12),
                ),
                clan_card(
                    ft.Column(controls_rows, spacing=16),
                    max_width=960,
                ),
            ],
            spacing=0,
        )

    content_column = [
        clan_header,
        *([message_banner(error_text)] if error_text else []),
        ft.Container(
            content=ft.Text(
                "Участники",
                size=22,
                weight=ft.FontWeight.W_800,
                color=CLAN_DARK,
            ),
            padding=ft.Padding.only(top=20, bottom=12),
        ),
        member_list,
    ]
    if owner_panel is not None:
        content_column.append(owner_panel)
    if is_member:
        content_column.append(
            ft.Container(
                content=clan_button(
                    "Выйти из клана",
                    on_click=handle_leave,
                    bgcolor=CLAN_ACCENT,
                    hover_bgcolor=CLAN_DARK,
                    padding=ft.Padding.symmetric(
                        horizontal=28,
                        vertical=12,
                    ),
                ),
                padding=ft.Padding.only(top=20),
            )
        )

    return clan_page(
        f"/clan/{clan.id}",
        [
            ft.Container(
                content=topbar,
                padding=ft.Padding.only(bottom=24),
            ),
            ft.Container(
                content=ft.Column(
                    content_column,
                    spacing=0,
                ),
                width=960,
            ),
        ],
    ) 