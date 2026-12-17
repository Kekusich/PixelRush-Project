import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


@pytest.mark.requirements('6.1', '6.2', '6.5')
async def test_i30_start_match():
    """Сценарий I30 из плана интеграционных тестов."""
    a, b, wa, wb, state, lid = await h.match()
    h.check(state['status'] == 'active' and await h.raw_match(state['id']) == state, 'Состояние матча неверно или не сохранено')
    h.check(not await h.R.exists('lobby_corridor:' + lid), 'Лобби не удалено')
    await h.req('GET', f'/lobby/{lid}', a, 404)
    await h.finish_case()


@pytest.mark.requirements('6.1')
async def test_i31_incomplete_lobby():
    """Сценарий I31 из плана интеграционных тестов."""
    a = await h.user()
    lid, wa, _ = await h.lobby(a)
    before = set(await h.R.keys('match:corridor:*'))
    await h.send(wa, type='start_match')
    h.check((await h.recv(wa, 'error'))['code'] == 'lobby_not_ready', 'Неверный код ошибки')
    await h.quiet(wa, 5.2)
    h.check((await h.raw_lobby(lid))['status'] == 'waiting', 'Лобби изменилось')
    h.check(not set(await h.R.keys('match:corridor:*')).difference(before), 'Матч создан')
    await h.finish_case()


@pytest.mark.requirements('6.3')
async def test_i32_cancel_start():
    """Сценарий I32 из плана интеграционных тестов."""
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


@pytest.mark.requirements('9.1')
async def test_i33_move_pawn():
    """Сценарий I33 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    current = s['current_turn_user_id']
    ws = wa if current == h.uid(a) else wb
    await h.send(ws, type='move_pawn', x=4, y=7)
    result = await h.updated_pair(wa, wb, s['id'])
    p = next((p for p in result['players'] if p['user_id'] == current))
    h.check((p['x'], p['y']) == (4, 7) and result['current_turn_user_id'] != current, 'Некорректный ход или смена очереди')
    h.check(result['turn_deadline'] > s['turn_deadline'], 'Время окончания хода не обновлено')
    await h.finish_case()


@pytest.mark.requirements('9.1')
async def test_i34_wrong_turn():
    """Сценарий I34 из плана интеграционных тестов."""
    a, b, wa, wb, s, _ = await h.match()
    wrong = wb if s['current_turn_user_id'] == h.uid(a) else wa
    other = wa if wrong is wb else wb
    await h.send(wrong, type='move_pawn', x=4, y=1)
    h.check((await h.recv(wrong, 'error'))['code'] == 'not_your_turn', 'Получена неверная ошибка')
    h.check(await h.raw_match(s['id']) == s, 'Состояние изменилось')
    await h.quiet(other)
    await h.finish_case()


@pytest.mark.requirements('9.2')
async def test_i35_place_wall():
    """Сценарий I35 из плана интеграционных тестов."""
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


@pytest.mark.requirements('9.2')
async def test_i36_duplicate_wall():
    """Сценарий I36 из плана интеграционных тестов."""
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


@pytest.mark.requirements('9.1', '9.3', '9.4')
async def test_i37_finish_match():
    """Сценарий I37 из плана интеграционных тестов."""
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


@pytest.mark.requirements('6.4')
async def test_i42_departure_cancels_countdown():
    """Проверяет отмену запуска при выходе участника во время отсчёта по ФТ-6.4."""
    owner, member = await h.user(), await h.user()
    lobby_id, ws_owner, ws_member = await h.lobby(owner, member)
    await h.send(ws_owner, type="start_match")
    state = (await h.recv(ws_owner, "lobby_state"))["lobby"]
    h.check(state["status"] == "countdown", "Обратный отсчёт не начался")
    await ws_member.close()
    state = (await h.recv(ws_owner, "lobby_state"))["lobby"]
    h.check(state["status"] == "waiting" and state["countdown_ends_at"] is None,
            "Выход участника не отменил обратный отсчёт")
    h.check(state["current_players"] == 1, "Вышедший участник остался в лобби")
    await h.asyncio.sleep(5.2)
    h.check(await h.R.get("lobby_corridor:" + lobby_id) is not None,
            "Лобби было запущено или удалено после отменённого отсчёта")
    h.check(not await h.R.keys("match:corridor:*"), "Матч создан после отмены отсчёта")
    await h.finish_case()


@pytest.mark.requirements('9.5')
async def test_i43_jump_over_opponent():
    """Проверяет перепрыгивание соперника, стоящего прямо впереди, по ФТ-9.5."""
    a, b, wa, wb, state, _ = await h.match()
    first = next(player for player in state["players"] if player["seat"] == 0)
    second = next(player for player in state["players"] if player["seat"] == 1)
    first["x"], first["y"] = 4, 4
    second["x"], second["y"] = 4, 3
    state["current_turn_user_id"] = first["user_id"]
    await h.R.set("match:corridor:" + state["id"], h.json.dumps(state), ex=3600)
    await h.send(wa if first["user_id"] == h.uid(a) else wb,
                 type="move_pawn", x=4, y=2)
    updated = await h.updated_pair(wa, wb, state["id"])
    moved = next(player for player in updated["players"] if player["user_id"] == first["user_id"])
    h.check((moved["x"], moved["y"]) == (4, 2),
            "Игрок не перепрыгнул соперника на соседней клетке")
    await h.finish_case()


@pytest.mark.requirements('9.6')
async def test_i44_wall_cannot_block_all_routes():
    """Проверяет сохранение маршрута к финишу по ФТ-9.6."""
    a, b, wa, wb, state, _ = await h.match()
    walls = [
        (5, 4, "V"), (7, 2, "H"), (5, 2, "H"), (7, 0, "V"),
        (3, 4, "V"), (7, 6, "V"), (7, 4, "V"), (4, 0, "H"),
        (1, 7, "H"), (1, 6, "H"), (3, 5, "H"), (1, 0, "V"),
        (2, 5, "V"), (4, 3, "H"), (7, 7, "H"), (2, 0, "V"),
        (1, 4, "H"), (6, 4, "H"),
    ]
    state["walls"] = [
        {"x": x, "y": y, "orientation": orientation}
        for x, y, orientation in walls
    ]
    for player in state["players"]:
        player["walls_left"] = 1
    current = next(player for player in state["players"] if player["seat"] == 0)
    state["current_turn_user_id"] = current["user_id"]
    await h.R.set("match:corridor:" + state["id"], h.json.dumps(state), ex=3600)
    before = await h.raw_match(state["id"])
    ws = wa if current["user_id"] == h.uid(a) else wb
    await h.send(ws, type="place_wall", x=0, y=7, orientation="V")
    h.check((await h.recv(ws, "error"))["code"] == "invalid_move",
            "Разрешена установка стены, полностью перекрывающей путь к финишу")
    h.check(await h.raw_match(state["id"]) == before,
            "После отклонения установки состояние матча изменилось")
    await h.finish_case()
