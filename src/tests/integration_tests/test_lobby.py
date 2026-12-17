import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


@pytest.mark.requirements('5.1')
async def test_i23_create_lobby():
    """Сценарий I23 из плана интеграционных тестов."""
    a = await h.user()
    lid, wa, _ = await h.lobby(a)
    state = await h.req('GET', f'/lobby/{lid}', a)
    h.check(state['current_players'] == 1 and state['max_players'] == 2 and (state['status'] == 'waiting'), 'Неверное состояние лобби')
    h.check((await h.raw_lobby(lid))['creator_id'] == h.uid(a), 'Неверный создатель лобби в Redis')
    h.check(any((x['id'] == lid for x in await h.req('GET', '/lobby?mode=corridor&format=2p', a))), 'Лобби отсутствует в списке')
    ws = await h.connect(a, 'lobby', lobby_id=lid)
    h.check((await h.recv(ws, 'lobby_state'))['lobby'] == state, 'Данные WebSocket не совпадают с данными API')
    await h.finish_case()


@pytest.mark.requirements('5.2')
async def test_i24_join_lobby():
    """Сценарий I24 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, _ = await h.lobby(a)
    await h.req('POST', f'/lobby/{lid}/join', b)
    wb = await h.connect(b, 'lobby', lobby_id=lid)
    sa, sb = ((await h.recv(wa, 'lobby_state'))['lobby'], (await h.recv(wb, 'lobby_state'))['lobby'])
    h.check(sa == sb == await h.req('GET', f'/lobby/{lid}', a), 'Состояния не совпадают')
    h.check(sa['current_players'] == 2 and {p['user_id'] for p in sa['players']} == {h.uid(a), h.uid(b)}, 'Неверный состав игроков')
    h.check((await h.raw_lobby(lid))['players'] == sa['players'], 'Данные Redis не совпадают')
    await h.finish_case()


@pytest.mark.requirements('5.2')
async def test_i25_full_lobby():
    """Сценарий I25 из плана интеграционных тестов."""
    a, b, c = (await h.user(), await h.user(), await h.user())
    lid, _, _ = await h.lobby(a, b)
    before = await h.raw_lobby(lid)
    h.check((await h.req('POST', f'/lobby/{lid}/join', c, 409))['error'] == 'lobby_full', 'Неверный код ошибки')
    h.check(await h.raw_lobby(lid) == before, 'Лобби изменилось')
    h.check((await h.req('GET', f'/lobby/{lid}', a))['current_players'] == 2, 'Количество игроков изменилось')
    await h.finish_case()


@pytest.mark.requirements('5.3')
async def test_i26_select_team():
    """Сценарий I26 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b, 'clash')
    await h.send(wa, type='select_team', team='azure')
    sa, sb = ((await h.recv(wa, 'lobby_state'))['lobby'], (await h.recv(wb, 'lobby_state'))['lobby'])
    h.check(sa == sb == await h.req('GET', f'/lobby/{lid}', a), 'Состояния не совпадают')
    h.check(sa['current_players'] == 2 and sa['teams']['azure'][0]['user_id'] == h.uid(a), 'Неверная команда')
    h.check(all((p['user_id'] != h.uid(a) for p in sa['unassigned'])), 'Игрок присутствует дважды')
    h.check((await h.raw_lobby(lid, 'clash'))['teams'] == sa['teams'], 'Данные Redis не совпадают')
    await h.finish_case()


@pytest.mark.requirements('5.3')
async def test_i27_full_team():
    """Сценарий I27 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b, 'clash')
    await h.send(wa, type='select_team', team='azure')
    await h.recv(wa, 'lobby_state')
    before = (await h.recv(wb, 'lobby_state'))['lobby']
    raw = await h.raw_lobby(lid, 'clash')
    await h.send(wb, type='select_team', team='azure')
    h.check((await h.recv(wb, 'error'))['code'] == 'team_full', 'Неверный код ошибки')
    h.check(await h.raw_lobby(lid, 'clash') == raw and await h.req('GET', f'/lobby/{lid}', a) == before, 'Состояние изменилось')
    await h.finish_case()


@pytest.mark.requirements('5.7')
async def test_i28_kick_player():
    """Сценарий I28 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b)
    await h.send(wa, type='kick_player', target_user_id=h.uid(b))
    h.check((await h.recv(wb, 'kicked_from_lobby'))['lobby_id'] == lid, 'Некорректное уведомление об исключении игрока')
    state = (await h.recv(wa, 'lobby_state'))['lobby']
    h.check(state['current_players'] == 1 and all((p['user_id'] != h.uid(b) for p in state['players'])), 'Пользователь B не удалён')
    h.check(await h.req('GET', f'/lobby/{lid}', a) == state, 'Данные API не обновлены')
    h.check((await h.raw_lobby(lid))['players'] == state['players'], 'Данные Redis не обновлены')
    await h.asyncio.wait_for(wb.wait_closed(), 2)
    await h.finish_case()


@pytest.mark.requirements('5.8')
async def test_i29_transfer_creator():
    """Сценарий I29 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b)
    await wa.close()
    state = (await h.recv(wb, 'lobby_state'))['lobby']
    h.check(state['creator_id'] == h.uid(b) and state['current_players'] == 1, 'Создатель лобби не сменился или число игроков неверно')
    h.check(await h.req('GET', f'/lobby/{lid}', b) == state, 'Данные API не обновлены')
    h.check((await h.raw_lobby(lid))['creator_id'] == h.uid(b), 'Неверный владелец в Redis')
    await h.finish_case()


@pytest.mark.requirements('5.4')
async def test_i39_filter_lobbies():
    """Проверяет фильтрацию по игровому режиму и числу игроков по ФТ-5.4."""
    user = await h.user()
    corridor, clash = await h.user(), await h.user()
    corridor_id, _, _ = await h.lobby(corridor, mode="corridor")
    clash_id = (await h.req("POST", "/lobby", clash, 201,
                            json={"mode": "clash", "format": "1x1"}))["id"]
    corridor_items = await h.req("GET", "/lobby?mode=corridor&format=2p", user)
    clash_items = await h.req("GET", "/lobby?mode=clash&format=1x1", user)
    h.check(any(item["id"] == corridor_id for item in corridor_items),
            "Фильтр не вернул лобби выбранного режима и формата")
    h.check(all(item["mode"] == "corridor" and item["format"] == "2p" for item in corridor_items),
            "Фильтр вернул лобби с другими параметрами")
    h.check(any(item["id"] == clash_id for item in clash_items),
            "Фильтр не вернул лобби Столкновения")
    h.check(all(item["mode"] == "clash" and item["format"] == "1x1" for item in clash_items),
            "Фильтр Столкновения вернул лобби с другими параметрами")
    await h.finish_case()


@pytest.mark.requirements('5.5')
async def test_i40_leave_lobby():
    """Проверяет выход участника из лобби по ФТ-5.5."""
    owner, member = await h.user(), await h.user()
    lobby_id, ws_owner, ws_member = await h.lobby(owner, member)
    await h.req("POST", f"/lobby/{lobby_id}/leave", member, 204)
    state = await h.req("GET", f"/lobby/{lobby_id}", owner)
    h.check(state["current_players"] == 1 and
            [player["user_id"] for player in state["players"]] == [h.uid(owner)],
            "После выхода состав лобби неверен")
    h.check((await h.raw_lobby(lobby_id))["players"] == state["players"],
            "Состав в Redis не обновлён")
    await h.finish_case()


@pytest.mark.requirements('5.5', '5.6')
async def test_i41_last_member_leaves_and_lobby_is_deleted():
    """Проверяет выход последнего участника и удаление пустого лобби по ФТ-5.5/5.6."""
    owner = await h.user()
    lobby_id, _, _ = await h.lobby(owner)
    await h.req("POST", f"/lobby/{lobby_id}/leave", owner, 204)
    h.check(await h.R.get(f"lobby_corridor:{lobby_id}") is None,
            "Пустое лобби не удалено из Redis")
    h.check((await h.req("GET", f"/lobby/{lobby_id}", owner, 404))["error"] == "lobby_not_found",
            "Пустое лобби осталось доступно")
    h.check(all(item["id"] != lobby_id for item in await h.req("GET", "/lobby", owner)),
            "Пустое лобби осталось в общем списке")
    await h.finish_case()
