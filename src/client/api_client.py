import httpx

from client.config import API_BASE_URL
from shared.enums.lobby import LobbyFormat, LobbyMode
from shared.schemas.clan import (
    ClanListItem,
    ClanResponse,
    CreateClanRequest,
    TransferOwnershipRequest,
    UpdateClanRequest,
)
from shared.schemas.lobby import CreateLobbyRequest, LobbyListItem, LobbyStateResponse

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
        if exc.status_code == 503:
            return exc.detail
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
    if not isinstance(body, dict):
        return "Ошибка сервера"
    if body.get("message") is not None:
        return str(body["message"])
    detail = body.get("detail")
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

    async def close(self) -> None:
        await self._http.aclose()

    # --- Lobbies ---
    async def list_lobbies(
        self, mode: LobbyMode | None = None, fmt: LobbyFormat | None = None
    ) -> list[LobbyListItem]:
        params: dict[str, str] = {}
        if mode is not None:
            params["mode"] = mode.value
        if fmt is not None:
            params["format"] = fmt.value
        raw = await self.get("/lobby", params=params)
        return [LobbyListItem.model_validate(item) for item in raw]

    async def create_lobby(self, mode: LobbyMode, fmt: LobbyFormat) -> LobbyStateResponse:
        payload = CreateLobbyRequest(mode=mode, format=fmt).model_dump(mode="json")
        raw = await self.post("/lobby", json=payload)
        return LobbyStateResponse.model_validate(raw)

    async def get_lobby(self, lobby_id: str) -> LobbyStateResponse:
        raw = await self.get(f"/lobby/{lobby_id}")
        return LobbyStateResponse.model_validate(raw)

    async def join_lobby(self, lobby_id: str) -> LobbyStateResponse:
        raw = await self.post(f"/lobby/{lobby_id}/join")
        return LobbyStateResponse.model_validate(raw)

    async def leave_lobby(self, lobby_id: str) -> None:
        await self.post(f"/lobby/{lobby_id}/leave")

    # --- Users / Profile ---
    async def refresh_me(self) -> dict:
        self.current_user = await self.get("/users/me")
        return self.current_user

    async def update_nickname(self, nickname: str) -> dict:
        self.current_user = await self.patch("/users/me", json={"nickname": nickname})
        return self.current_user

    async def upload_avatar(self, filename: str, data: bytes, content_type: str) -> dict:
        files = {"file": (filename, data, content_type)}
        self.current_user = await self._request("POST", "/users/me/avatar", files=files)
        return self.current_user

    # --- Clans ---
    async def list_clans(self) -> list[ClanListItem]:
        raw = await self.get("/clans")
        return [ClanListItem.model_validate(item) for item in raw]

    async def create_clan(self, name: str, description: str) -> ClanResponse:
        payload = CreateClanRequest(name=name, description=description).model_dump(mode="json")
        raw = await self.post("/clans", json=payload)
        self.current_user = await self.refresh_me()
        return ClanResponse.model_validate(raw)

    async def get_clan(self, clan_id: int) -> ClanResponse:
        raw = await self.get(f"/clans/{clan_id}")
        return ClanResponse.model_validate(raw)

    async def join_clan(self, clan_id: int) -> ClanResponse:
        raw = await self.post(f"/clans/{clan_id}/join")
        self.current_user = await self.refresh_me()
        return ClanResponse.model_validate(raw)

    async def leave_clan(self) -> None:
        await self.post("/clans/leave")
        if self.current_user is not None:
            self.current_user["clan_id"] = None

    async def update_clan(self, clan_id: int, name: str | None = None, description: str | None = None) -> ClanResponse:
        payload = UpdateClanRequest(name=name, description=description).model_dump(mode="json", exclude_none=True)
        raw = await self.patch(f"/clans/{clan_id}", json=payload)
        return ClanResponse.model_validate(raw)

    async def transfer_clan_ownership(self, clan_id: int, nickname: str) -> ClanResponse:
        payload = TransferOwnershipRequest(nickname=nickname).model_dump(mode="json")
        raw = await self.post(f"/clans/{clan_id}/transfer", json=payload)
        return ClanResponse.model_validate(raw)

    async def disband_clan(self, clan_id: int) -> None:
        await self._request("DELETE", f"/clans/{clan_id}")
        if self.current_user is not None:
            self.current_user["clan_id"] = None