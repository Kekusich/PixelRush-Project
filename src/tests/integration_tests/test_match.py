import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


async def test_i33_start_match():
    """Сценарий I33 из плана интеграционных тестов."""
    a, b, wa, wb, state, lid = await h.match()
    h.check(state['status'] == 'active' and await h.raw_match(state['id']) == state, 'Состояние матча неверно или не сохранено')
    h.check(not await h.R.exists('lobby_corridor:' + lid), 'Лобби не удалено')
    await h.req('GET', f'/lobby/{lid}', a, 404)
    await h.finish_case()


async def test_i34_incomplete_lobby():
    """Сценарий I34 из плана интеграционных тестов."""
    a = await h.user()
    lid, wa, _ = await h.lobby(a)
    before = set(await h.R.keys('match:corridor:*'))
    await h.send(wa, type='start_match')
    h.check((await h.recv(wa, 'error'))['code'] == 'lobby_not_ready', 'Неверный код ошибки')
    await h.quiet(wa, 5.2)
    h.check((await h.raw_lobby(lid))['status'] == 'waiting', 'Лобби изменилось')
    h.check(not set(await h.R.keys('match:corridor:*')).difference(before), 'Матч создан')
    await h.finish_case()


async def test_i35_cancel_start():
    """Сценарий I35 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b)
    before = set(await h.R.keys('match:corridor:*'))
    await h.send(wa, type='start_match')
    await h.recv(wa, 'lobby_state')
    await h.recv(wb, 'lobby_state')
    await h.send(wa, type='cancel_start')
    for ws in (wa, wb):
        state = (await h.recv(ws, 'lobby_state'))['lobby']
        h.check(state['status'] == 'waiting' and state['countdown_ends_at'] is None, 'Отсчёт не отменён')
    await h.asyncio.gather(h.quiet(wa, 5.2), h.quiet(wb, 5.2))
    raw = await h.raw_lobby(lid)
    h.check(raw['status'] == 'waiting' and raw['countdown_ends_at'] is None, 'Отсчёт не отменён в Redis')
    h.check(not set(await h.R.keys('match:corridor:*')).difference(before), 'Матч создан')
    await h.finish_case()


async def test_i36_move_pawn():
    """Сценарий I36 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    current = s['current_turn_user_id']
    ws = wa if current == h.uid(a) else wb
    await h.send(ws, type='move_pawn', x=4, y=7)
    result = await h.updated_pair(wa, wb, s['id'])
    p = next((p for p in result['players'] if p['user_id'] == current))
    h.check((p['x'], p['y']) == (4, 7) and result['current_turn_user_id'] != current, 'Некорректный ход или смена очереди')
    h.check(result['turn_deadline'] > s['turn_deadline'], 'Время окончания хода не обновлено')
    await h.finish_case()


async def test_i37_wrong_turn():
    """Сценарий I37 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    wrong = wb if s['current_turn_user_id'] == h.uid(a) else wa
    other = wa if wrong is wb else wb
    await h.send(wrong, type='move_pawn', x=4, y=1)
    h.check((await h.recv(wrong, 'error'))['code'] == 'not_your_turn', 'Получена неверная ошибка')
    h.check(await h.raw_match(s['id']) == s, 'Состояние изменилось')
    await h.quiet(other)
    await h.finish_case()


async def test_i38_place_wall():
    """Сценарий I38 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    current = s['current_turn_user_id']
    await h.send(wa if current == h.uid(a) else wb, type='place_wall', x=0, y=0, orientation='H')
    result = await h.updated_pair(wa, wb, s['id'])
    h.check(result['walls'] == [{'x': 0, 'y': 0, 'orientation': 'H'}], 'Стена отсутствует')
    h.check(result['current_turn_user_id'] != current, 'Очередь хода не изменилась')
    for old, new in zip(s['players'], result['players']):
        h.check((old['x'], old['y']) == (new['x'], new['y']), 'Фишка переместилась')
        h.check(new['walls_left'] == old['walls_left'] - int(old['user_id'] == current), 'Неверное количество оставшихся стен')
    await h.finish_case()


async def test_i39_duplicate_wall():
    """Сценарий I39 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    current = s['current_turn_user_id']
    first, second = (wa, wb) if current == h.uid(a) else (wb, wa)
    await h.send(first, type='place_wall', x=0, y=0, orientation='H')
    before = await h.updated_pair(wa, wb, s['id'])
    await h.send(second, type='place_wall', x=0, y=0, orientation='H')
    h.check((await h.recv(second, 'error'))['code'] == 'invalid_move', 'Неверный код ошибки')
    h.check(await h.raw_match(s['id']) == before, 'Состояние изменилось')
    await h.quiet(first)
    await h.finish_case()


async def test_i40_finish_match():
    """Сценарий I40 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    p = next((p for p in s['players'] if p['seat'] == 0))
    p['x'], p['y'] = (4, 1)
    other = next((p for p in s['players'] if p['seat'] == 1))
    other['x'], other['y'] = (3, 0)
    await h.R.set('match:corridor:' + s['id'], h.json.dumps(s), ex=3600)
    await h.send(wa if h.uid(a) == p['user_id'] else wb, type='move_pawn', x=4, y=0)
    result = await h.updated_pair(wa, wb, s['id'])
    h.check(result['status'] == 'finished' and result['winner_user_id'] == p['user_id'], 'Неверный победитель или статус матча')
    h.check('\u043a\u0440\u0430\u044f' in result['win_reason'], 'Неверная причина победы')
    h.check(0 < await h.R.ttl('match:corridor:' + s['id']) <= 30, 'Неверный срок хранения завершённого матча')
    h.check(s['id'] not in h.match_service._turn_tasks, 'Таймер продолжает работать')
    await h.finish_case()


async def test_i41_surrender():
    """Сценарий I41 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    await h.send(wb, type='surrender_match')
    result = await h.updated_pair(wa, wb, s['id'])
    h.check(result['status'] == 'finished' and result['winner_user_id'] == h.uid(a), 'Неверный победитель или статус матча')
    h.check(not next((p for p in result['players'] if p['user_id'] == h.uid(b)))['active'], 'Игрок B по-прежнему активен')
    h.check('\u043f\u043e\u043a\u0438\u043d\u0443\u043b\u0438' in result['win_reason'], 'Неверная причина завершения матча')
    await h.finish_case()


async def test_i42_turn_timeout():
    """Сценарий I42 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    sa = (await h.recv(wa, 'match_state', timeout=32))['match']
    sb = (await h.recv(wb, 'match_state'))['match']
    h.check(sa == sb == await h.raw_match(s['id']), 'Состояния после истечения времени не совпадают')
    h.check(sa['current_turn_user_id'] != s['current_turn_user_id'] and sa['turn_deadline'] > s['turn_deadline'], 'Очередь хода не перешла к другому игроку или таймер не обновлён')
    p = next((p for p in sa['players'] if p['user_id'] == s['current_turn_user_id']))
    h.check(p['missed_turns'] == 1, 'Неверное число пропущенных ходов')
    h.check(sa['walls'] == s['walls'] and [(p['x'], p['y']) for p in sa['players']] == [(p['x'], p['y']) for p in s['players']], 'Холст изменился')
    await h.finish_case()


async def test_i43_forbidden_connection():
    """Сценарий I43 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    wc = await h.connect(await h.user(), 'match', match_id=s['id'])
    await h.recv(wc, 'connected')
    h.check((await h.recv(wc, 'error'))['code'] == 'forbidden', 'Неверный код ошибки')
    try:
        await wc.recv()
        raise AssertionError('Сервер не закрыл соединение после отказа в доступе')
    except h.websockets.ConnectionClosed:
        pass
    h.check(await h.raw_match(s['id']) == s, 'Состояние изменено посторонним пользователем')
    await h.finish_case()
