import pytest

from unittest.mock import AsyncMock

from server.wbsockets.manager import ConnectionManager
from shared.enums.ws import WsCloseCode


class FakeWebSocket:
    def __init__(self, name="ws", fail=False):
        self.name = name
        self.sent = []
        self.closed = None
        self._fail = fail

    async def accept(self):
        pass

    async def send_json(self, payload):
        if self._fail:
            raise RuntimeError("connection closed")
        self.sent.append(("json", payload))

    async def send_bytes(self, data):
        if self._fail:
            raise RuntimeError("connection closed")
        self.sent.append(("bytes", data))

    async def close(self, code=None):
        self.closed = code


@pytest.fixture
def mgr():
    m = ConnectionManager()
    m._register = AsyncMock()
    m._unregister = AsyncMock()
    return m


def connect_kwargs(ws, user_id=0):
    return dict(
        channel="lobby",
        ws=ws,
        user_id=user_id,
        nickname=f"N{user_id}",
        channel_id="abc",
    )


# Broadcast достигает всех участников комнаты
@pytest.mark.asyncio
async def test_broadcast_reaches_room_members(mgr):
    ws1, ws2, outsider = FakeWebSocket("1"), FakeWebSocket("2"), FakeWebSocket("x")
    await mgr.connect(**connect_kwargs(ws1, 1))
    await mgr.connect(**connect_kwargs(ws2, 2))
    await mgr.connect(channel="lobby", ws=outsider, user_id=3, nickname="N3", channel_id="other")

    await mgr.broadcast("lobby:abc", {"type": "test"})

    assert any(p[1] == {"type": "test"} for p in ws1.sent)
    assert any(p[1] == {"type": "test"} for p in ws2.sent)
    assert outsider.sent == []


# «Мертвый» сокет отключается при рассылке
@pytest.mark.asyncio
async def test_broadcast_disconnects_dead_socket(mgr):
    dead = FakeWebSocket("dead", fail=True)
    alive = FakeWebSocket("alive")
    await mgr.connect(**connect_kwargs(dead, 1))
    await mgr.connect(**connect_kwargs(alive, 2))

    await mgr.broadcast("lobby:abc", {"type": "test"})

    assert dead not in mgr._connections
    assert alive in mgr._connections


# kick_from_room закрывает только целевого пользователя
@pytest.mark.asyncio
async def test_kick_from_room_closes_target_only(mgr):
    target, other = FakeWebSocket("target"), FakeWebSocket("other")
    await mgr.connect(**connect_kwargs(target, 1))
    await mgr.connect(**connect_kwargs(other, 2))

    await mgr.kick_from_room("lobby:abc", 1, {"type": "kicked"})

    assert target.closed == WsCloseCode.FORBIDDEN
    assert other.closed is None
    assert target not in mgr._connections
    assert other in mgr._connections
    assert any(p[1] == {"type": "kicked"} for p in target.sent)


# после отключения последнего участника пустая комната
# должна удаляться из реестра
@pytest.mark.asyncio
async def test_disconnect_cleans_empty_room(mgr):
    ws1, ws2 = FakeWebSocket("1"), FakeWebSocket("2")
    await mgr.connect(**connect_kwargs(ws1, 1))
    await mgr.connect(**connect_kwargs(ws2, 2))

    await mgr.disconnect(ws1)
    await mgr.disconnect(ws2)

    assert "lobby:abc" not in mgr._rooms 