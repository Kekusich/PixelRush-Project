
import flet as ft

from client.api_client import get_api
from client.styles import (
    CLAN_ACCENT,
    CLAN_DARK,
    CLAN_LIGHT,
    CLAN_SURFACE,
    clan_button,
    clan_card,
    clan_page,
    clan_row_divider,
    clan_topbar,
)
from client.views.clans import ClanMember, find_clan


def _member_row(member: ClanMember) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Text(
                    member.name,
                    size=17,
                    weight=ft.FontWeight.W_500,
                    color=CLAN_DARK,
                ),
                ft.Text(
                    member.role.upper(),
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=CLAN_ACCENT,
                )
                if member.role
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

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    params = ft.use_route_params()
    clan = find_clan(params.get("clan_id"))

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

    async def go_home(e):
        await page.push_route("/")

    async def go_profile(e):
        await page.push_route("/profile")

    async def go_clans(e):
        await page.push_route("/clans")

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

    if clan is None:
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
                *(
                    row
                    for i, member in enumerate(clan.members)
                    for row in ([clan_row_divider()] if i > 0 else [])
                    + [_member_row(member)]
                ),
            ],
            spacing=0,
        ),
        max_width=960,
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
                    [
                        clan_header,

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

                        ft.Container(
                            content=clan_button(
                                "Выйти из клана",
                                on_click=go_clans,
                                bgcolor=CLAN_ACCENT,
                                hover_bgcolor=CLAN_DARK,
                                padding=ft.Padding.symmetric(
                                    horizontal=28,
                                    vertical=12,
                                ),
                            ),
                            padding=ft.Padding.only(top=20),
                        ),
                    ],
                    spacing=0,
                ),
                width=960,
            ),
        ],
    )
