import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


async def test_i18_initial_canvas():
    """Сценарий I18 из плана интеграционных тестов."""
    u = await h.user()
    await h.canvas_service.stop()
    board = bytearray(h.BOARD_CELLS)
    board[20 * 512 + 10] = h.PALETTE_INDEX['#000000']
    await h.R.set('canvas', bytes(board))
    await h.canvas_service.start()
    queue = h.asyncio.Queue()
    c = h.WsClient(queue.put_nowait)
    try:
        await c.connect('canvas', u['session_token'])
        connected = await h.asyncio.wait_for(queue.get(), 3)
        h.check(connected['type'] == 'connected', 'Не получено сообщение connected')
        data = h.unpack_board_init(await h.asyncio.wait_for(queue.get(), 3))
        h.check(data[:3] == (512, 512, 1) and len(data[3]) == h.BOARD_CELLS, 'Неверные размеры холста в протоколе')
        h.check(data[3] == board, 'Начальное состояние холста не совпадает')
    finally:
        await c.close()
    await h.finish_case()


async def test_i19_broadcast_pixel():
    """Сценарий I19 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    wa, _ = await h.canvas(a)
    wb, _ = await h.canvas(b)
    x, y = (11, 20)
    h.check((await h.R.get('canvas'))[y * 512 + x] == 0, 'Исходный пиксель не белый')
    await h.send(wa, type='place_pixel', x=x, y=y, color='#000000')
    for ws in (wa, wb):
        h.check((x, y, 4, h.uid(a)) in h.unpack_pixels_batch(await h.recv(ws, 'bytes')), 'Не получен пакет обновлений пикселей')
    await h.waitfor(lambda: h.count(a), lambda n: n == 1)
    h.check((await h.R.get('canvas'))[y * 512 + x] == (await h.snapshot())[y * 512 + x] == 4, 'Пиксель не сохранён')
    h.check((await h.req('GET', '/users/me', a))['pixels_placed'] == 1 and await h.count(b) == 0, 'Неверные значения счётчиков')
    await h.finish_case()


async def test_i20_cooldown():
    """Сценарий I20 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    wa, _ = await h.canvas(a)
    wa2, _ = await h.canvas(a)
    wb, initial = await h.canvas(b)
    await h.send(wa, type='place_pixel', x=21, y=20, color='#000000')
    await h.send(wa2, type='place_pixel', x=22, y=20, color='#000000')
    cooldown = await h.recv(wa2, 'cooldown')
    h.check(cooldown['retry_after'] > 0 and (cooldown['x'], cooldown['y']) == (22, 20), 'Неверные данные о времени ожидания')
    batch = h.unpack_pixels_batch(await h.recv(wb, 'bytes'))
    h.check((21, 20, 4, h.uid(a)) in batch and (not any((p[:2] == (22, 20) for p in batch))), 'Некорректная рассылка обновлений')
    await h.quiet(wb)
    await h.waitfor(lambda: h.count(a), lambda n: n == 1)
    for board in (await h.R.get('canvas'), await h.snapshot(), h.canvas_service._board):
        h.check(board[20 * 512 + 22] == initial[3][20 * 512 + 22], 'Пиксель изменился после отклонения запроса')
    await h.finish_case()


async def test_i21_invalid_color():
    """Сценарий I21 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    wa, initial = await h.canvas(a)
    wb, _ = await h.canvas(b)
    await h.send(wa, type='place_pixel', x=31, y=20, color='#123456')
    h.check((await h.recv(wa, 'error'))['code'] == 'invalid_color', 'Получена неверная ошибка')
    await h.quiet(wb)
    await h.canvas_service.flush_now()
    h.check(await h.count(a) == 0, 'Счётчик изменился')
    for board in (await h.R.get('canvas'), await h.snapshot(), h.canvas_service._board):
        h.check(board[20 * 512 + 31] == initial[3][20 * 512 + 31], 'Пиксель изменился')
    await h.finish_case()


async def test_i22_restore_canvas():
    """Сценарий I22 из плана интеграционных тестов."""
    u = await h.user()
    await h.canvas_service.stop()
    board = bytearray(h.BOARD_CELLS)
    board[20 * 512 + 10] = h.PALETTE_INDEX['#000000']
    data = bytes(board)
    await h.DB.execute('UPDATE canvas_snapshots SET pixels=$1 WHERE id=1', data)
    await h.R.delete('canvas')
    await h.canvas_service.start()
    _, state = await h.canvas(u)
    h.check(bytes(state[3]) == data == await h.R.get('canvas'), 'Восстановленные данные не совпадают')
    await h.finish_case()


async def test_i23_database_outage():
    """Сценарий I23 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    wa, _ = await h.canvas(a)
    wb, _ = await h.canvas(b)
    failed_flush = h.asyncio.Event()

    class FlushFailure(h.logging.Handler):
        def emit(self, record):
            if record.levelno >= h.logging.WARNING and 'PostgreSQL' in record.getMessage():
                failed_flush.set()

    capture = FlushFailure()
    logger = h.logging.getLogger('server.services.canvas_service')
    logger.addHandler(capture)
    h.subprocess.run(['docker', 'stop', '-t', '1', 'pixelrush-integration-pg'], check=True, capture_output=True)
    try:
        await h.send(wa, type='place_pixel', x=41, y=20, color='#000000')
        h.check((41, 20, 4, h.uid(a)) in h.unpack_pixels_batch(await h.recv(wb, 'bytes')), 'Рассылка не выполнена при недоступности БД')
        await h.asyncio.wait_for(failed_flush.wait(), timeout=30)
        h.check(h.canvas_service._stats.get(h.uid(a)) == 1 and h.canvas_service._changed, 'Несохранённые изменения потеряны после неудачной записи')
    finally:
        logger.removeHandler(capture)
        h.subprocess.run(['docker', 'start', 'pixelrush-integration-pg'], check=True, capture_output=True)
        h.DB = await h.connect_database()
    await h.waitfor(lambda: h.count(a), lambda n: n == 1, timeout=25)
    h.check((await h.snapshot())[20 * 512 + 41] == 4, 'Не удалось восстановить снимок холста')
    await h.asyncio.sleep(10.5)
    h.check(await h.count(a) == 1, 'Счётчик увеличен повторно после повторной попытки')
    await h.finish_case()


async def test_i24_invalid_message():
    """Сценарий I24 из плана интеграционных тестов."""
    wa, before = await h.canvas(await h.user())
    await wa.send('{')
    h.check((await h.recv(wa, 'error'))['code'] == 'invalid_json', 'Получена неверная ошибка')
    await h.send(wa, type='ping')
    await h.recv(wa, 'pong')
    h.check(h.canvas_service._board == before[3], 'Холст изменился')
    await h.finish_case()


async def test_i25_wrong_channel():
    """Сценарий I25 из плана интеграционных тестов."""
    a = await h.user()
    lid, la, _ = await h.lobby(a, mode='clash')
    before = await h.raw_lobby(lid, 'clash')
    wa, _ = await h.canvas(a)
    await h.send(wa, type='select_team', team='azure')
    h.check((await h.recv(wa, 'error'))['code'] == 'wrong_channel', 'Получена неверная ошибка')
    h.check(await h.raw_lobby(lid, 'clash') == before, 'Лобби изменилось')
    state = await h.req('GET', f'/lobby/{lid}', a)
    h.check(state['teams'] == before['teams'] and state['unassigned'] == before['unassigned'], 'Данные API изменились')
    await h.quiet(la)
    await h.finish_case()
