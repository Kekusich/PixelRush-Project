import httpx

from client.config import API_BASE_URL


class ApiClient:
    def __init__(self) -> None:
        self._http = httpx.AsyncClient(base_url=API_BASE_URL, timeout=5.0)

    def set_token(self, token: str) -> None:
        self._http.headers["Authorization"] = f"Bearer {token}"

    async def get(self, path: str, **kwargs) -> dict:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, json: dict | None = None, **kwargs) -> dict:
        return await self._request("POST", path, json=json, **kwargs)

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        response = await self._http.request(method, path, **kwargs)
        response.raise_for_status()  # TODO: разбор {"detail": ...} в клиентские исключения
        return response.json()

    async def close(self) -> None:
        await self._http.aclose()