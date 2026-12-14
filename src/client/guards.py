from typing import Callable

import flet as ft

from client.api_client import ApiClient
from client.context import get_api
from client.styles import PAGE_GRADIENT

GuardCheck = Callable[[ApiClient], str | None]


def require_auth(api: ApiClient) -> str | None:
    return None if api.token else "/auth/login"


def guest_only(api: ApiClient) -> str | None:
    return "/" if api.token else None


def require_match_result(api: ApiClient) -> str | None:
    if not api.token:
        return "/auth/login"
    if not getattr(api, "last_match_result", None):
        return "/minigames"
    return None


def guarded(view_component, check: GuardCheck):
    @ft.component
    def GuardedView():
        page = ft.context.page
        api = get_api()
        redirect_to = check(api)

        def do_redirect():
            if redirect_to and redirect_to != page.route:
                page.navigate(redirect_to)

        ft.use_effect(do_redirect, [redirect_to])

        if redirect_to:
            return ft.View(
                padding=0,
                bgcolor=ft.Colors.TRANSPARENT,
                controls=[ft.Container(gradient=PAGE_GRADIENT, expand=True)],
            )

        return view_component()

    return GuardedView
