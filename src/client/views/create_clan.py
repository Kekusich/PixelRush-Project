import flet as ft

from client.api_client import get_api
from client.styles import (
    COLOR_ERROR,
    CLAN_DARK,
    CLAN_SURFACE,
    clan_button,
    clan_card,
    clan_input,
    clan_page,
    clan_topbar,
    message_banner,
    text_button,
)
from client.views.clans import CLANS, ClanInfo, ClanMember, MAX_CLAN_MEMBERS

CLAN_NAME_MAX_LENGTH = 40


@ft.component
def CreateClanView():
    page = ft.context.page
    api = get_api()

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    if not api.token:
        return ft.View(
            route="/clans/create",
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

    clan_name, set_clan_name = ft.use_state("")
    clan_description, set_clan_description = ft.use_state("")
    error_text, set_error = ft.use_state("")

    async def go_clans(e=None):
        await page.push_route("/clans")

    async def go_home(e):
        await page.push_route("/")

    async def handle_create(e=None):
        if not clan_name.strip():
            set_error("Введите название клана")
            return
        if len(clan_name.strip()) > CLAN_NAME_MAX_LENGTH:
            set_error(
                f"Название клана должно быть до {CLAN_NAME_MAX_LENGTH} символов"
            )
            return
        if not clan_description.strip():
            set_error("Введите описание клана")
            return

        set_error("")
        new_clan = ClanInfo(
            clan_id=max((c.id for c in CLANS), default=0) + 1,
            name=clan_name.strip(),
            description=clan_description.strip(),
            members=[ClanMember(api.current_user["email"] if api.current_user else "Вы", role="Глава клана")],
            members_total=1,
            max_members=MAX_CLAN_MEMBERS,
        )
        CLANS.append(new_clan)
        await go_clans()

    topbar = ft.Row(
        [
            clan_topbar(
                right_controls=[
                    clan_button("Назад к кланам", on_click=go_clans),
                ],
                on_home=go_home,
            )
        ],
        alignment=ft.MainAxisAlignment.CENTER,
    )

    form = clan_card(
        ft.Column(
            [
                clan_input(
                    "Название клана",
                    hint="Например, Пиксельные Волки",
                    value=clan_name,
                    max_length=CLAN_NAME_MAX_LENGTH,
                    on_change=lambda e: set_clan_name(e.control.value),
                    on_submit=handle_create,
                ),
                clan_input(
                    "Описание клана",
                    hint="Расскажи, чем занимается клан",
                    multiline=True,
                    value=clan_description,
                    on_change=lambda e: set_clan_description(e.control.value),
                ),
                message_banner(error_text, COLOR_ERROR) if error_text else ft.Container(),
                ft.Container(height=4),
                ft.Row(
                    [
                        clan_button(
                            "Создать клан",
                            on_click=handle_create,
                            padding=ft.Padding.symmetric(horizontal=28, vertical=14),
                        ),
                        text_button("Отмена", on_click=go_clans),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=16,
                ),
            ],
            spacing=24,
        ),
        max_width=560,
    )

    return clan_page(
        "/clans/create",
        [
            ft.Container(content=topbar, padding=ft.Padding.only(bottom=56)),
            ft.Container(
                content=ft.Column(
                    [
                        ft.Text(
                            "Создание клана",
                            size=36,
                            weight=ft.FontWeight.W_800,
                            color=CLAN_DARK,
                            text_align=ft.TextAlign.CENTER,
                        ),
                        form,
                    ],
                    spacing=24,
                ),
                max_width=560,
            ),
        ],
    )
