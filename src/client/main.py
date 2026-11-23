import flet as ft
from client.views.profile import create_profile_page
from client.views.home import create_home_page
from client.views.auth import create_auth_page
from client.views.clans import create_clans_list, create_clan_page, create_clan_form
from client.views.minigames import create_minigames_page, create_lobby_form, create_lobby_room
from client.views.match import create_clash_match, create_corridor_match, create_match_result
from client.views.profile_edit import create_profile_edit
from client.views.canvas_page import create_canvas_page

def main(page: ft.Page):
    page.title = "PixelRush"
    page.padding = 0
    page.spacing = 0
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

    def route_change(e=None):
        page.clean()
        route = page.route

        if route == "/":
            page.add(create_home_page(page))
        elif route == "/profile":
            page.add(create_profile_page(page))
        elif route == "/profile/edit" or route == "/profile-edit":
            page.add(create_profile_edit(page))
        
        # Авторизация
        elif route == "/login":
            page.add(create_auth_page(page, "login"))
        elif route == "/register":
            page.add(create_auth_page(page, "register"))
        elif route == "/forgot":
            page.add(create_auth_page(page, "forgot"))
            
        # Кланы
        elif route == "/clans":
            page.add(create_clans_list(page))
        elif route == "/clans/create":
            page.add(create_clan_form(page))
        elif route == "/clan":
            page.add(create_clan_page(page))
            
        # Мини-игры
        elif route == "/minigames":
            page.add(create_minigames_page(page))
        elif route == "/minigames/create":
            page.add(create_lobby_form(page))
        elif route == "/lobby":
            page.add(create_lobby_room(page))
            
        # Матчи
        elif route == "/match/clash":
            page.add(create_clash_match(page))
        elif route == "/match/corridor":
            page.add(create_corridor_match(page))
        elif route == "/match/win":
            page.add(create_match_result(page, True))
        elif route == "/match/defeat":
            page.add(create_match_result(page, False))
        elif route == "/canvas":
            page.add(create_canvas_page(page))
            
        else:
            page.add(
                ft.Container(
                    content=ft.Column([
                        ft.Text("Эта страница пока не перенесена", size=24, color="#562747"),
                        ft.Button("Вернуться на главную", on_click=lambda e: page.navigate("/")),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER),
                    expand=True, alignment=ft.Alignment.CENTER, bgcolor="#FFC59E"
                )
            )
        page.update()

    page.on_route_change = route_change
    route_change()

if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER, port=8100)