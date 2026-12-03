import httpx
import flet as ft


from client.config import API_BASE_URL

API_PREFIX = "/api"
SESSION_STORAGE_KEY = "session_token"


class ApiError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def humanize_error(exc: Exception) -> str:
    if isinstance(exc, ApiError):
        if exc.status_code == 422:
            return "Проверьте корректность заполненных полей"
        if exc.status_code >= 500:
            return "Внутренняя ошибка сервера"
        return exc.detail
    if isinstance(exc, httpx.RequestError):
        return "Сервер недоступен. Проверьте подключение и попробуйте позже"
    return "Неизвестная ошибка. Попробуйте позже"


def _extract_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except Exception:
        return response.text or "Ошибка сервера"
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, list):
        parts = [
            str(item.get("msg", item)) if isinstance(item, dict) else str(item)
            for item in detail
        ]
        return "; ".join(parts)
    return str(detail) if detail is not None else "Ошибка сервера"


class ApiClient:
    def __init__(self, prefs=None) -> None:
        self._prefs = prefs
        self.token: str | None = None
        self.current_user: dict | None = None
        self._http = self._make_http()

    def _make_http(self) -> httpx.AsyncClient:
        client = httpx.AsyncClient(base_url=API_BASE_URL, timeout=5.0)
        if self.token:
            client.headers["Authorization"] = f"Bearer {self.token}"
        return client

    def _ensure_http(self) -> httpx.AsyncClient:
        if self._http.is_closed:
            self._http = self._make_http()
        return self._http

    def set_token(self, token: str) -> None:
        self.token = token
        self._http.headers["Authorization"] = f"Bearer {token}"

    def clear_token(self) -> None:
        self.token = None
        self.current_user = None
        self._http.headers.pop("Authorization", None)

    async def get(self, path: str, **kwargs) -> dict:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, json: dict | None = None, **kwargs) -> dict:
        return await self._request("POST", path, json=json, **kwargs)

    async def patch(self, path: str, json: dict | None = None, **kwargs) -> dict:
        return await self._request("PATCH", path, json=json, **kwargs)

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        http = self._ensure_http()
        response = await http.request(method, f"{API_PREFIX}{path}", **kwargs)
        if response.status_code >= 400:
            raise ApiError(response.status_code, _extract_detail(response))
        if response.status_code == 204:
            return {}
        return response.json()


    async def save_session(self, response: dict) -> dict:
        self.set_token(response["session_token"])
        self.current_user = response["user"]
        if self._prefs is not None:
            await self._prefs.set(SESSION_STORAGE_KEY, response["session_token"])
        return self.current_user

    async def restore_session(self) -> bool:
        token = None
        if self._prefs is not None:
            token = await self._prefs.get(SESSION_STORAGE_KEY)
        if not token:
            return False
        self.set_token(token)
        try:
            self.current_user = await self.get("/users/me")
            return True
        except ApiError as exc:
            if exc.status_code == 401:
                await self.forget_session()
            return False
        except httpx.RequestError:
            self.clear_token()
            return False

    async def forget_session(self) -> None:
        self.clear_token()
        if self._prefs is not None:
            await self._prefs.remove(SESSION_STORAGE_KEY)

    async def logout(self) -> None:
        try:
            await self.post("/auth/logout")
        finally:
            await self.forget_session()

    def _extract_user(self, data) -> dict | None:
        if not isinstance(data, dict):
            return None
        nested = data.get("user")
        if isinstance(nested, dict):
            return nested
        if "id" in data or "email" in data or "avatar_url" in data:
            return data
        return None

    async def refresh_user(self) -> dict:
        self.current_user = await self.get("/users/me")
        return self.current_user

    async def update_profile(self, payload: dict) -> dict:
        data = await self.patch("/users/me", json=payload)
        user = self._extract_user(data)
        if user is not None:
            self.current_user = user
        return self.current_user

    async def upload_avatar(self, filename: str, content: bytes) -> dict:
        data = await self.post("/users/me/avatar", files={"file": (filename, content)})
        user = self._extract_user(data)
        if user is not None:
            self.current_user = user
        return self.current_user

    async def close(self) -> None:
        await self._http.aclose()


ApiContext = ft.create_context(None)

def get_api() -> ApiClient:
    api = ft.use_context(ApiContext)
    if api is None:
        raise RuntimeError("ApiContext is not initialized!")
    return api