from client.api_client import ApiClient
from client.context import ApiContext, get_api
from client.styles import COLOR_DARK, page_wrapper, primary_button, setup_page_theme
from client.views.auth import ForgotPasswordView, LoginView, RegisterView
from client.views.canvas import CanvasView
from client.views.home import HomeView
from client.views.profile_edit import EditProfileView
from client.views.profile import ProfileView
from client.views.create_lobby import CreateLobbyView
from client.views.lobby_room import LobbyRoomView
from client.views.minigames import MinigamesView
from client.views.clans import ClansView
from client.views.clan import ClanView
from client.views.create_clan import CreateClanView
import flet as ft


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


def protected(view_component):
    @ft.component
    def GuardedView():
        page = ft.context.page
        api = get_api()

        def redirect_if_guest():
            if not api.token:
                page.navigate("/auth/login")

        ft.use_effect(redirect_if_guest, [api.token])

        if not api.token:
            return ft.View(padding=0, controls=[])

        return view_component()

    return GuardedView


def guest_only(view_component):
    @ft.component
    def GuestView():
        page = ft.context.page
        api = get_api()

        def redirect_if_authed():
            if api.token:
                page.navigate("/")

        ft.use_effect(redirect_if_authed, [api.token])

        if api.token:
            return ft.View(padding=0, controls=[])

        return view_component()

    return GuestView


ProtectedHomeView = protected(HomeView)
ProtectedCanvasView = protected(CanvasView)
ProtectedProfileView = protected(ProfileView)
ProtectedEditProfileView = protected(EditProfileView)
ProtectedMinigamesView = protected(MinigamesView)
ProtectedCreateLobbyView = protected(CreateLobbyView)
ProtectedLobbyRoomView = protected(LobbyRoomView)
ProtectedClansView = protected(ClansView)
ProtectedClanView = protected(ClanView)
ProtectedCreateClanView = protected(CreateClanView)

GuestLoginView = guest_only(LoginView)
GuestRegisterView = guest_only(RegisterView)
GuestForgotPasswordView = guest_only(ForgotPasswordView)

ROUTES = [
    ft.Route(index=True, component=ProtectedHomeView),
    ft.Route(path="/auth/login", component=GuestLoginView),
    ft.Route(path="/auth/register", component=GuestRegisterView),
    ft.Route(path="/auth/forgot", component=GuestForgotPasswordView),
    ft.Route(path="/canvas", component=ProtectedCanvasView),
    ft.Route(path="/profile", component=ProtectedProfileView),
    ft.Route(path="/profile/edit", component=ProtectedEditProfileView),
    ft.Route(path="/minigames", component=ProtectedMinigamesView),
    ft.Route(path="/minigames/create", component=ProtectedCreateLobbyView),
    ft.Route(path="/minigames/lobby/:lobby_id", component=ProtectedLobbyRoomView),
    ft.Route(path="/clans", component=ProtectedClansView),
    ft.Route(path="/clans/create", component=ProtectedCreateClanView),
    ft.Route(path="/clan/:clan_id", component=ProtectedClanView),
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
    api = ApiClient(prefs)

    async def handle_disconnect(e):
        await api.close()
    page.on_disconnect = handle_disconnect

    page.render_views(lambda: ApiContext(api, Root))


if __name__ == "__main__":
    ft.run(main, assets_dir="assets", view=ft.AppView.WEB_BROWSER, port=8100)