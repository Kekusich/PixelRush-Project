from urllib.parse import urlencode

import flet as ft

from client.config import WS_BASE_URL
from client.context import get_api
from client.styles import PAGE_GRADIENT


@ft.component
def CanvasView():
    api = get_api()

    async def open_static_canvas():
        user = api.current_user or {}
        my_id = user.get("user_id") or user.get("id") or ""
        query = urlencode({
            "token": api.token or "",
            "ws_base": WS_BASE_URL,
            "user_id": str(my_id),
        })
        await ft.UrlLauncher().launch_url(
            f"/static/canvas.html?{query}",
            web_only_window_name="_self",
        )

    ft.use_effect(open_static_canvas, [])

    return ft.View(
        route="/canvas",
        padding=0,
        bgcolor=ft.Colors.TRANSPARENT,
        controls=[ft.Container(gradient=PAGE_GRADIENT, expand=True)],
    )