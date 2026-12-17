import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


async def test_i26_create_lobby():
    """Сценарий I26 из плана интеграционных тестов."""
    a = await h.user()
    lid, wa, _ = await h.lobby(a)
    state = await h.req('GET', f'/lobby/{lid}', a)
    h.check(state['current_players'] == 1 and state['max_players'] == 2 and (state['status'] == 'waiting'), 'Неверное состояние лобби')
    h.check((await h.raw_lobby(lid))['creator_id'] == h.uid(a), 'Неверный создатель лобби в Redis')
    h.check(any((x['id'] == lid for x in await h.req('GET', '/lobby?mode=corridor&format=2p', a))), 'Лобби отсутствует в списке')
    ws = await h.connect(a, 'lobby', lobby_id=lid)
    h.check((await h.recv(ws, 'lobby_state'))['lobby'] == state, 'Данные WebSocket не совпадают с данными API')
    await h.finish_case()


async def test_i27_join_lobby():
    """Сценарий I27 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, _ = await h.lobby(a)
    await h.req('POST', f'/lobby/{lid}/join', b)
    wb = await h.connect(b, 'lobby', lobby_id=lid)
    sa, sb = ((await h.recv(wa, 'lobby_state'))['lobby'], (await h.recv(wb, 'lobby_state'))['lobby'])
    h.check(sa == sb == await h.req('GET', f'/lobby/{lid}', a), 'Состояния не совпадают')
    h.check(sa['current_players'] == 2 and {p['user_id'] for p in sa['players']} == {h.uid(a), h.uid(b)}, 'Неверный состав игроков')
    h.check((await h.raw_lobby(lid))['players'] == sa['players'], 'Данные Redis не совпадают')
    await h.finish_case()


async def test_i28_full_lobby():
    """Сценарий I28 из плана интеграционных тестов."""
    a, b, c = (await h.user(), await h.user(), await h.user())
    lid, _, _ = await h.lobby(a, b)
    before = await h.raw_lobby(lid)
    h.check((await h.req('POST', f'/lobby/{lid}/join', c, 409))['error'] == 'lobby_full', 'Неверный код ошибки')
    h.check(await h.raw_lobby(lid) == before, 'Лобби изменилось')
    h.check((await h.req('GET', f'/lobby/{lid}', a))['current_players'] == 2, 'Количество игроков изменилось')
    await h.finish_case()


async def test_i29_select_team():
    """Сценарий I29 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b, 'clash')
    await h.send(wa, type='select_team', team='azure')
    sa, sb = ((await h.recv(wa, 'lobby_state'))['lobby'], (await h.recv(wb, 'lobby_state'))['lobby'])
    h.check(sa == sb == await h.req('GET', f'/lobby/{lid}', a), 'Состояния не совпадают')
    h.check(sa['current_players'] == 2 and sa['teams']['azure'][0]['user_id'] == h.uid(a), 'Неверная команда')
    h.check(all((p['user_id'] != h.uid(a) for p in sa['unassigned'])), 'Игрок присутствует дважды')
    h.check((await h.raw_lobby(lid, 'clash'))['teams'] == sa['teams'], 'Данные Redis не совпадают')
    await h.finish_case()


async def test_i30_full_team():
    """Сценарий I30 из плана интеграционных тестов."""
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


async def test_i31_kick_player():
    """Сценарий I31 из плана интеграционных тестов."""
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


async def test_i32_transfer_creator():
    """Сценарий I32 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    lid, wa, wb = await h.lobby(a, b)
    await wa.close()
    state = (await h.recv(wb, 'lobby_state'))['lobby']
    h.check(state['creator_id'] == h.uid(b) and state['current_players'] == 1, 'Создатель лобби не сменился или число игроков неверно')
    h.check(await h.req('GET', f'/lobby/{lid}', b) == state, 'Данные API не обновлены')
    h.check((await h.raw_lobby(lid))['creator_id'] == h.uid(b), 'Неверный владелец в Redis')
    await h.finish_case()
