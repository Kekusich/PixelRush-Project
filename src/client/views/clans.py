import flet as ft

from client.api_client import humanize_error
from client.context import get_api
from client.styles import (
    CLAN_HOVER,
    COLOR_DARK,
    COLOR_LIGHT_DARK,
    COLOR_SURFACE,
    clan_button,
    clan_card,
    clan_page,
    clan_row_divider,
    header,
    message_banner,
    nav_button,
)


@ft.component
def ClanRow(clan, my_clan_id: int | None, page, on_error):
    api = get_api()
    hovered, set_hovered = ft.use_state(False)
    joining, set_joining = ft.use_state(False)

    async def go_clan(e=None):
        page.navigate(f"/clan/{clan.id}")

    async def handle_join(e=None):
        if joining:
            return
        set_joining(True)
        try:
            await api.join_clan(clan.id)
            await go_clan()
        except Exception as exc:
            on_error(humanize_error(exc))
            set_joining(False)

    def handle_hover(e):
        set_hovered(e.data in (True, "true"))

    is_my_clan = my_clan_id is not None and my_clan_id == clan.id
    if is_my_clan:
        action = clan_button(
            "Вы участник",
            on_click=go_clan,
            padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        )
    else:
        action = clan_button(
            "Вступить",
            on_click=handle_join,
            padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        )

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Text(
                        clan.name,
                        size=19,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_DARK,
                    ),
                    width=200,
                    on_click=go_clan,
                    ink=True,
                ),
                ft.Text(
                    clan.description,
                    size=15,
                    color=COLOR_LIGHT_DARK,
                    expand=True,
                ),
                ft.Text(
                    f"{clan.current_members}/{clan.max_members} человек(а)",
                    size=15,
                    color=COLOR_LIGHT_DARK,
                    text_align=ft.TextAlign.RIGHT,
                ),
                action,
            ],
            spacing=20,
        ),
        padding=ft.Padding.symmetric(horizontal=24, vertical=18),
        bgcolor=CLAN_HOVER if hovered else COLOR_SURFACE,
        on_hover=handle_hover,
    )


@ft.component
def ClansView():
    page = ft.context.page
    api = get_api()

    clans, set_clans = ft.use_state(None)
    error_text, set_error_text = ft.use_state(None)

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    async def load_clans():
        try:
            set_clans(await api.list_clans())
        except Exception as exc:
            set_error_text(humanize_error(exc))
            set_clans([])

    ft.use_effect(lambda: load_clans(), [])

    async def go_home(e=None):
        page.navigate("/")

    async def go_create(e=None):
        page.navigate("/clans/create")

    topbar = ft.Container(
        content=header(
            title="PixelRush",
            on_title_click=lambda _: page.navigate("/"),
            right_controls=[
                nav_button("На главную", on_click=go_home),
            ],
        ),
        padding=ft.Padding.symmetric(horizontal=40, vertical=24),
        max_width=1000,
    )

    page_head = ft.Row(
        [
            ft.Text(
                "Кланы",
                size=36,
                weight=ft.FontWeight.W_800,
                color=COLOR_DARK,
            ),
            clan_button(
                "Создать клан",
                on_click=go_create,
                padding=ft.Padding.symmetric(horizontal=24, vertical=14),
            ),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        spacing=24,
    )

    if clans is None:
        list_content = ft.Container(
            content=ft.ProgressRing(color=COLOR_DARK),
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding.symmetric(vertical=24),
        )
    elif not clans:
        list_content = ft.Container(
            content=ft.Text(
                "Пока нет ни одного клана. Создай первый!",
                size=16,
                color=COLOR_LIGHT_DARK,
                text_align=ft.TextAlign.CENTER,
            ),
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding.symmetric(vertical=24),
        )
    else:
        my_clan_id = api.current_user.get("clan_id") if api.current_user else None
        list_content = ft.Column(
            [
                row
                for i, clan in enumerate(clans)
                for row in ([clan_row_divider()] if i > 0 else [])
                + [ClanRow(clan, my_clan_id, page, set_error_text)]
            ],
            spacing=0,
        )

    clan_list = clan_card(list_content, max_width=960)

    return clan_page(
        "/clans",
        [
            ft.Container(content=topbar, padding=ft.Padding.only(bottom=56)),
            ft.Container(
                content=ft.Column(
                    [
                        page_head,
                        *([message_banner(error_text, ft.Colors.RED)] if error_text else []),
                        clan_list,
                    ],
                    spacing=32,
                ),
                max_width=960,
            ),
        ],
    ) 