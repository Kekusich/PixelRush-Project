from client.api_client import ApiClient, ApiContext, get_api
from client.styles import COLOR_DARK, page_wrapper, primary_button, setup_page_theme
from client.views.auth import LoginView, RegisterView, ForgotPasswordView
from client.views.clans import ClansView
from client.views.clan import ClanView
from client.views.create_clan import CreateClanView
from client.views.home import HomeView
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


ROUTES = [
    ft.Route(index=True, component=HomeView),
    ft.Route(path="/auth/login", component=LoginView),
    ft.Route(path="/auth/register", component=RegisterView),
    ft.Route(path="/auth/forgot", component=ForgotPasswordView),
    ft.Route(path="/clans", component=ClansView),
    ft.Route(path="/clans/create", component=CreateClanView),
    ft.Route(path="/clan/:clan_id", component=ClanView),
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
                controls=[
                    page_wrapper(
                        ft.Column(
                            [ft.ProgressRing()],
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        )
                    )
                ],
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
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8100) 