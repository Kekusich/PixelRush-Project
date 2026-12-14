import flet as ft

from client.api_client import ApiClient
from client.context import ApiContext, get_api
from client.guards import guarded, guest_only, require_auth, require_match_result
from client.styles import COLOR_DARK, page_wrapper, primary_button, setup_page_theme
from client.views.auth import ForgotPasswordView, LoginView, RegisterView
from client.views.canvas import CanvasView
from client.views.create_lobby import CreateLobbyView
from client.views.home import HomeView
from client.views.lobby_room import LobbyRoomView
from client.views.match_corridor import MatchCorridorView
from client.views.match_result import MatchResultView
from client.views.minigames import MinigamesView
from client.views.profile import ProfileView
from client.views.profile_edit import EditProfileView
from client.views.clans import ClansView
from client.views.clan import ClanView
from client.views.create_clan import CreateClanView


@ft.component
def NotFoundView():
    page = ft.context.page
    return page_wrapper(
        ft.Column(
            [
                ft.Text(
                    "404", size=48, weight=ft.FontWeight.BOLD, color=COLOR_DARK
                ),
                ft.Text("Страница не найдена", size=18, color=COLOR_DARK),
                ft.Container(height=10),
                primary_button(
                    "На главную", on_click=lambda _: page.navigate("/"), width=220
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )


ROUTES = [
    ft.Route(index=True, component=guarded(HomeView, require_auth)),
    ft.Route(path="/auth/login", component=guarded(LoginView, guest_only)),
    ft.Route(path="/auth/register", component=guarded(RegisterView, guest_only)),
    ft.Route(path="/auth/forgot", component=guarded(ForgotPasswordView, guest_only)),
    ft.Route(path="/canvas", component=guarded(CanvasView, require_auth)),
    ft.Route(path="/profile", component=guarded(ProfileView, require_auth)),
    ft.Route(path="/profile/edit", component=guarded(EditProfileView, require_auth)),
    ft.Route(path="/minigames", component=guarded(MinigamesView, require_auth)),
    ft.Route(path="/minigames/create", component=guarded(CreateLobbyView, require_auth)),
    ft.Route(path="/minigames/lobby/:lobby_id", component=guarded(LobbyRoomView, require_auth)),
    ft.Route(path="/minigames/match/corridor/:match_id", component=guarded(MatchCorridorView, require_auth)),
    ft.Route(path="/minigames/match/result", component=guarded(MatchResultView, require_match_result)),
    ft.Route(path="/clans", component=guarded(ClansView, require_auth)),
    ft.Route(path="/clans/create", component=guarded(CreateClanView, require_auth)),
    ft.Route(path="/clan/:clan_id", component=guarded(ClanView, require_auth)),
]


@ft.component
def Root():
    api = get_api()
    ready, set_ready = ft.use_state(False)

    async def restore():
        await api.restore_session()
        set_ready(True)

    ft.use_effect(lambda: restore(), [])

    if not ready:
        return [
            ft.View(
                route="/",
                padding=0,
                bgcolor=ft.Colors.TRANSPARENT,
                controls=[page_wrapper(ft.ProgressRing(color=COLOR_DARK))],
            )
        ]
    return ft.Router(routes=ROUTES, not_found=NotFoundView, manage_views=True)


def main(page: ft.Page):
    setup_page_theme(page)

    prefs = ft.SharedPreferences()
    page.services.append(prefs)
    api = ApiClient(prefs)

    async def handle_disconnect(e):
        await api.close()

    page.on_disconnect = handle_disconnect

    page.render_views(lambda: ApiContext(api, Root))


if __name__ == "__main__":
    ft.run(main, assets_dir="assets", view=ft.AppView.WEB_BROWSER, port=8100)