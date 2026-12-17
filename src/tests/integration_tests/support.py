"""Общие клиенты HTTP/WebSocket и проверки состояния базы данных для интеграционных сценариев."""
import asyncio
import hashlib
import io
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import time
TEST_DIR = Path(__file__).resolve().parent
project_candidates = [
    Path(os.environ.get('PIXELRUSH_PROJECT_ROOT', TEST_DIR)),
    TEST_DIR.parent / 'pixel rush' / 'pixel-project',
    *TEST_DIR.parents,
]
ROOT = next((path for path in project_candidates if (path / 'src/server/main.py').is_file()), None)
if ROOT is None:
    raise RuntimeError('Задайте PIXELRUSH_PROJECT_ROOT — путь к проекту с src/server/main.py')
OUT = TEST_DIR / '.artifacts'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.update({'POSTGRES_HOST': '127.0.0.1', 'POSTGRES_PORT': '15432', 'POSTGRES_DB': 'integration', 'POSTGRES_USER': 'integration', 'POSTGRES_PASSWORD': 'integration_only', 'REDIS_HOST': '127.0.0.1', 'REDIS_PORT': '16379', 'REDIS_PASSWORD': '', 'REDIS_DB': '0', 'DB_ENGINE_POOL_PRE_PING': 'true', 'DB_ENGINE_POOL_RECYCLE': '60', 'DB_ENGINE_POOL_SIZE': '5', 'DB_ENGINE_MAX_OVERFLOW': '5', 'DB_ENGINE_POOL_TIMEOUT': '5', 'API_SERVICE_PORT': '18000', 'API_BASE_URL': 'http://127.0.0.1:18000', 'WS_BASE_URL': 'ws://127.0.0.1:18000', 'UPLOADS_DIR': str(OUT / 'uploads'), 'DEBUG': 'false'})
sys.path.insert(0, str(ROOT / 'src'))
import asyncpg
import httpx
import uvicorn
import websockets
from redis.asyncio import Redis
from PIL import Image
from client.api_client import ApiClient, ApiError
from client.ws_client import WsClient
from server.main import app
from server.core.postgres import async_engine
from server.models.base import Base
from server.services.canvas_service import canvas_service
from server.services.match_service import match_service
from shared.board import BOARD_CELLS, PALETTE_INDEX, unpack_board_init, unpack_pixels_batch
HTTP = None
R = None
DB = None
SOCKETS = []
PW = 'PixelRush123'
USER_COUNTER = 0
SERVER_ERRORS = []

class ErrorCapture(logging.Handler):

    def emit(self, record):
        if record.levelno >= logging.ERROR:
            SERVER_ERRORS.append(self.format(record))

def check(condition, message):
    if not condition:
        raise AssertionError(message)

async def req(method, path, user=None, status=200, **kw):
    headers = {'Authorization': 'Bearer ' + user['session_token']} if user else {}
    response = await HTTP.request(method, '/api' + path, headers=headers, **kw)
    check(response.status_code == status, f'{method} {path}: ожидался код HTTP {status}, получен {response.status_code}: {response.text[:600]}')
    await asyncio.sleep(0.03)
    return response.json() if response.content else None

async def user(email=None):
    global USER_COUNTER
    USER_COUNTER += 1
    return await req('POST', '/auth/register', status=201, json={'email': email or f'testuser{USER_COUNTER}@example.com', 'password': PW})

def uid(u):
    return u['user']['id']

async def session(u):
    key = 'session:' + hashlib.sha256(u['session_token'].encode()).hexdigest()
    raw = await R.get(key)
    return json.loads(raw) if raw else None

async def dbuser(u):
    return await DB.fetchrow('SELECT * FROM users WHERE id=$1', uid(u))

async def recv(ws, kind=None, predicate=None, timeout=3):
    async with asyncio.timeout(timeout):
        while True:
            raw = await ws.recv()
            obj = raw if isinstance(raw, bytes) else json.loads(raw)
            if kind == 'bytes' and (not isinstance(obj, bytes)):
                continue
            if kind and kind != 'bytes' and (not isinstance(obj, dict) or obj.get('type') != kind):
                continue
            if predicate and (not predicate(obj)):
                continue
            return obj

async def quiet(ws, seconds=0.4):
    try:
        msg = await asyncio.wait_for(ws.recv(), seconds)
    except asyncio.TimeoutError:
        return
    raise AssertionError(f'Неожиданное сообщение: {str(msg)[:200]}')

async def connect(u, channel='canvas', **params):
    from urllib.parse import urlencode
    query = urlencode({'token': u['session_token'], **params})
    ws = await websockets.connect(f'ws://127.0.0.1:18000/ws/{channel}?{query}')
    SOCKETS.append(ws)
    return ws

async def send(ws, **data):
    await ws.send(json.dumps(data))

async def canvas(u):
    ws = await connect(u)
    await recv(ws, 'connected')
    initial = unpack_board_init(await recv(ws, 'bytes'))
    return (ws, initial)

async def waitfor(fn, predicate, timeout=13):
    end = time.monotonic() + timeout
    while True:
        value = await fn()
        if predicate(value):
            return value
        if time.monotonic() > end:
            raise AssertionError(f'Условие не выполнено за {timeout} с; последнее значение: {str(value)[:150]}')
        await asyncio.sleep(0.15)

async def count(u):
    return await DB.fetchval('SELECT pixels_placed FROM users WHERE id=$1', uid(u))

async def snapshot():
    return await DB.fetchval('SELECT pixels FROM canvas_snapshots WHERE id=1')

async def clan(a, b=None):
    k = await req('POST', '/clans', a, 201, json={'name': 'TestClan', 'description': 'Test clan'})
    if b:
        await req('POST', f"/clans/{k['id']}/join", b)
    return k['id']

async def lobby(a, b=None, mode='corridor'):
    l = await req('POST', '/lobby', a, 201, json={'mode': mode, 'format': '2p' if mode == 'corridor' else '1x1'})
    wa = await connect(a, 'lobby', lobby_id=l['id'])
    await recv(wa, 'connected')
    await recv(wa, 'lobby_state')
    wb = None
    if b:
        await req('POST', f"/lobby/{l['id']}/join", b)
        wb = await connect(b, 'lobby', lobby_id=l['id'])
        await recv(wb, 'connected')
        await recv(wb, 'lobby_state')
        await recv(wa, 'lobby_state')
    return (l['id'], wa, wb)

async def raw_lobby(lid, mode='corridor'):
    return json.loads(await R.get(f'lobby_{mode}:{lid}'))

async def match():
    a, b = (await user(), await user())
    lid, la, lb = await lobby(a, b)
    await send(la, type='start_match')
    await recv(la, 'lobby_state')
    await recv(lb, 'lobby_state')
    start = await recv(la, 'match_started', timeout=7)
    check(await recv(lb, 'match_started') == start, 'Идентификаторы матчей не совпадают')
    mid = start['match_id']
    wa, wb = (await connect(a, 'match', match_id=mid), await connect(b, 'match', match_id=mid))
    sa, sb = ((await recv(wa, 'match_state'))['match'], (await recv(wb, 'match_state'))['match'])
    check(sa == sb, 'Начальные состояния матча не совпадают')
    return (a, b, wa, wb, sa, lid)

async def raw_match(mid):
    return json.loads(await R.get('match:corridor:' + mid))

def png():
    output = io.BytesIO()
    Image.new('RGB', (2, 2), 'red').save(output, format='PNG')
    return output.getvalue()

async def avatar(u):
    data = png()
    p = await req('POST', '/users/me/avatar', u, files={'file': ('test.png', data, 'image/png')})
    return (p['avatar_url'], data)

async def updated_pair(wa, wb, mid):
    sa, sb = ((await recv(wa, 'match_state'))['match'], (await recv(wb, 'match_state'))['match'])
    check(sa == sb == await raw_match(mid), 'Состояния матча на клиентах и в Redis не совпадают')
    return sa

async def close_connections():
    for ws in SOCKETS:
        await ws.close()
    SOCKETS.clear()
    await asyncio.sleep(.15)


async def connect_database():
    for attempt in range(60):
        try:
            return await asyncpg.connect(host='127.0.0.1', port=15432,
                                         user='integration', password='integration_only',
                                         database='integration', timeout=2)
        except (OSError, asyncpg.PostgresError):
            if attempt == 59:
                raise
            await asyncio.sleep(.5)

async def finish_case():
    await close_connections()
    check(not SERVER_ERRORS, 'Необработанные ошибки сервера:\n' + '\n'.join(SERVER_ERRORS))

