import flet as ft

from client.api_client import ApiClient

ApiContext = ft.create_context(None)

def get_api() -> ApiClient:
    api = ft.use_context(ApiContext)
    if api is None:
        raise RuntimeError("ApiContext не инициализирован! Это плохо! Очень плохо!")
    return api
