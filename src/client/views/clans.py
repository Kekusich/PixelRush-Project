import flet as ft

from client.api_client import get_api
from client.styles import (
    CLAN_DARK,
    CLAN_HOVER,
    CLAN_LIGHT,
    CLAN_SURFACE,
    clan_button,
    clan_card,
    clan_page,
    clan_row_divider,
    clan_topbar,
)

MAX_CLAN_MEMBERS = 25

class ClanMember:
    def __init__(self, name: str, role: str = "") -> None:
        self.name = name
        self.role = role


class ClanInfo:
    def __init__(
        self,
        clan_id: int,
        name: str,
        description: str,
        members: list[ClanMember],
        members_total: int = None,
        max_members: int = MAX_CLAN_MEMBERS,
    ) -> None:
        self.id = clan_id
        self.name = name
        self.description = description
        self.members = members
        self.members_total = members_total if members_total is not None else len(members)
        self.max_members = max_members

    @property
    def member_count(self) -> int:
        return self.members_total


CLANS: list[ClanInfo] = [
    ClanInfo(
        clan_id=1,
        name="Клан 1",
        description="Описание клана 1",
        members=[
            ClanMember("Игрок 1", role="Глава клана"),
            ClanMember("Игрок 2"),
            ClanMember("Игрок 3"),
            ClanMember("Игрок 4"),
            ClanMember("Игрок 5"),
            ClanMember("Игрок 6"),
        ],
        members_total=6,
    ),
    ClanInfo(
        clan_id=2,
        name="Клан 2",
        description="Описание клана 2",
        members=[
            ClanMember("Игрок 1", role="Глава клана"),
            ClanMember("Игрок 2"),
        ],
        members_total=2,
    ),
    ClanInfo(
        clan_id=3,
        name="Клан 3",
        description="Описание клана 3",
        members=[
            ClanMember("Игрок 1", role="Глава клана"),
            ClanMember("Игрок 2"),
        ],
        members_total=2,
    ),
    ClanInfo(
        clan_id=4,
        name="Клан 4",
        description="Описание клана 4",
        members=[
            ClanMember("Игрок 1", role="Глава клана"),
        ],
        members_total=1,
    ),
    ClanInfo(
        clan_id=5,
        name="Клан 5",
        description="Описание клана 5",
        members=[
            ClanMember("Игрок 1", role="Глава клана"),
            ClanMember("Игрок 2"),
        ],
        members_total=2,
    ),
]


def find_clan(clan_id) -> ClanInfo | None:
    try:
        clan_id = int(clan_id)
    except (TypeError, ValueError):
        return None
    for clan in CLANS:
        if clan.id == clan_id:
            return clan
    return None


@ft.component
def ClanRow(clan: ClanInfo, page):
    hovered, set_hovered = ft.use_state(False)

    def go_clan(e):
        page.navigate(f"/clan/{clan.id}")

    def handle_hover(e):
        set_hovered(e.data in (True, "true"))

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Text(
                        clan.name,
                        size=19,
                        weight=ft.FontWeight.BOLD,
                        color=CLAN_DARK,
                    ),
                    width=200,
                    on_click=go_clan,
                    ink=True,
                ),
                ft.Text(
                    clan.description,
                    size=15,
                    color=CLAN_LIGHT,
                    expand=True,
                ),
                ft.Text(
                    f"{clan.member_count}/{clan.max_members} человек(а)",
                    size=15,
                    color=CLAN_LIGHT,
                    text_align=ft.TextAlign.RIGHT,
                ),
                clan_button(
                    "Вступить",
                    on_click=go_clan,
                    padding=ft.Padding.symmetric(horizontal=18, vertical=10),
                ),
            ],
            spacing=20,
        ),
        padding=ft.Padding.symmetric(horizontal=24, vertical=18),
        bgcolor=CLAN_HOVER if hovered else CLAN_SURFACE,
        on_hover=handle_hover,
    )


@ft.component
def ClansView():
    page = ft.context.page
    api = get_api()

    def check_auth():
        if not api.token:
            page.navigate("/auth/login")

    ft.use_effect(check_auth, [api.token])

    if not api.token:
        return ft.View(
            route="/clans",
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

    async def go_create(e):
        await page.push_route("/clans/create")

    topbar = ft.Row(
        [
            clan_topbar(
                right_controls=[
                    clan_button("На главную", on_click=go_home),
                ],
                on_home=go_home,
            )
        ],
        alignment=ft.MainAxisAlignment.CENTER,
    )

    page_head = ft.Row(
        [
            ft.Text(
                "Кланы",
                size=36,
                weight=ft.FontWeight.W_800,
                color=CLAN_DARK,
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

    clan_list = clan_card(
        ft.Column(
            [
                *(
                    row
                    for i, clan in enumerate(CLANS)
                    for row in ([clan_row_divider()] if i > 0 else [])
                    + [ClanRow(clan, page)]
                ),
            ],
            spacing=0,
        ),
        max_width=960,
    )

    if not CLANS:
        clan_list = clan_card(
            ft.Container(
                content=ft.Text(
                    "Пока нет ни одного клана. Создай первый!",
                    size=16,
                    color=CLAN_LIGHT,
                ),
                padding=ft.Padding.symmetric(vertical=12),
            ),
            max_width=960,
        )

    return clan_page(
        "/clans",
        [
            ft.Container(content=topbar, padding=ft.Padding.only(bottom=56)),
            ft.Container(
                content=ft.Column(
                    [page_head, clan_list],
                    spacing=32,
                ),
                max_width=960,
            ),
        ],
    )
