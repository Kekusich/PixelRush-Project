"""Временные сервисы Docker и реальный сервер HTTP/WebSocket для интеграционных тестов."""
import asyncio
import logging
import socket
import subprocess
import time

import pytest
import pytest_asyncio

from . import support as h


def docker(*args):
    return subprocess.run(["docker", *args], check=True, capture_output=True, text=True, timeout=60)


@pytest.fixture(scope="session")
def containers():
    """Не используем повторно и не удаляем уже существующие контейнеры или тома Docker."""
    names = ("pixelrush-integration-pg", "pixelrush-integration-redis")
    existing = docker("ps", "-a", "--format", "{{.Names}}").stdout.splitlines()
    if set(names).intersection(existing):
        pytest.fail('Контейнеры с именами для интеграционных тестов уже существуют; удалите или переименуйте их перед запуском.')
    for port in (15432, 16379, 18000):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                pytest.fail(f'Тестовый порт {port} уже занят.')
    created = []
    try:
        docker("run", "-d", "--name", names[0], "-e", "POSTGRES_USER=integration",
               "-e", "POSTGRES_PASSWORD=integration_only", "-e", "POSTGRES_DB=integration",
               "-p", "127.0.0.1:15432:5432", "postgres:16")
        created.append(names[0])
        docker("run", "-d", "--name", names[1], "-p", "127.0.0.1:16379:6379", "redis:7")
        created.append(names[1])
        for _ in range(60):
            try:
                docker("exec", names[0], "pg_isready", "-h", "127.0.0.1", "-U", "integration", "-d", "integration")
                docker("exec", names[1], "redis-cli", "ping")
                break
            except subprocess.CalledProcessError:
                time.sleep(.5)
        else:
            pytest.fail('Тестовые сервисы PostgreSQL/Redis не готовы к работе.')
        yield
    finally:
        for name in reversed(created):
            docker("rm", "-f", "-v", name)


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def integration_server(containers):
    from server.settings import settings
    from server.wbsockets.handlers.lobby import LobbyWsHandler
    from server.wbsockets.router import CHANNEL_HANDLERS

    # Прерываем выполнение до очистки данных, если другой набор тестов импортировал рабочие настройки.
    assert settings.POSTGRES_PORT == 15432 and settings.POSTGRES_DB == "integration"
    assert settings.REDIS_PORT == 16379 and settings.REDIS_DB == 0
    h.R = h.Redis(host="127.0.0.1", port=16379, decode_responses=False)
    h.DB = await h.connect_database()
    server = None
    task = None
    capture = h.ErrorCapture()
    logger = logging.getLogger("uvicorn.error")
    try:
        async with h.async_engine.begin() as conn:
            await conn.run_sync(h.Base.metadata.create_all)
        await h.DB.execute("INSERT INTO canvas_snapshots(id,pixels) VALUES(1,$1)", bytes(h.BOARD_CELLS))
        server = h.uvicorn.Server(h.uvicorn.Config(h.app, host="127.0.0.1", port=18000,
                                                   log_level="warning", access_log=False))
        logger.addHandler(capture)
        task = asyncio.create_task(server.serve())
        await h.waitfor(lambda: asyncio.sleep(0, result=server.started), bool, 15)
        h.HTTP = h.httpx.AsyncClient(base_url="http://127.0.0.1:18000", timeout=10)
        yield
    finally:
        await h.close_connections()
        pending = list(h.match_service._turn_tasks.values())
        for handler in CHANNEL_HANDLERS.values():
            if isinstance(handler, LobbyWsHandler):
                pending.extend(handler._countdown_tasks.values())
        for timer in pending:
            timer.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
        if h.HTTP:
            await h.HTTP.aclose()
        if task:
            server.should_exit = True
            await asyncio.wait_for(task, 15)
        logger.removeHandler(capture)
        await h.DB.close()
        await h.R.aclose()


@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def clean_state(integration_server):
    """Каждый сценарий можно запускать отдельно или в произвольном порядке."""
    from server.wbsockets.manager import manager
    from server.wbsockets.router import CHANNEL_HANDLERS

    await h.close_connections()
    tasks = list(h.match_service._turn_tasks.values())
    h.match_service._turn_tasks.clear()
    for handler in CHANNEL_HANDLERS.values():
        countdowns = getattr(handler, "_countdown_tasks", {})
        tasks.extend(countdowns.values())
        countdowns.clear()
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    await h.canvas_service.stop()
    manager._rooms.clear()
    manager._connections.clear()
    await h.R.flushdb()
    await h.DB.execute("TRUNCATE users, clans, canvas_snapshots RESTART IDENTITY CASCADE")
    await h.DB.execute("INSERT INTO canvas_snapshots(id,pixels) VALUES(1,$1)", bytes(h.BOARD_CELLS))
    h.canvas_service._last_place.clear()
    await h.canvas_service.start()
    h.SERVER_ERRORS.clear()
    h.USER_COUNTER = 0
    try:
        yield
    finally:
        await h.close_connections()
