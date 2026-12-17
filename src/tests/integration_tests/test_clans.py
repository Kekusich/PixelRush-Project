import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


async def test_i10_create_clan():
    """Сценарий I10 из плана интеграционных тестов."""
    a = await h.user()
    k = await h.clan(a)
    item = next((x for x in await h.req('GET', '/clans') if x['id'] == k))
    h.check(item['current_members'] == 1, 'Неверное количество участников')
    h.check(await h.DB.fetchval('SELECT owner_id FROM clans WHERE id=$1', k) == h.uid(a), 'Неверный глава клана')
    h.check((await h.dbuser(a))['clan_id'] == (await h.session(a))['clan_id'] == k, 'Неверные данные о членстве в хранилищах')
    for path in ('/users/me', '/auth/me'):
        h.check((await h.req('GET', path, a))['clan_id'] == k, 'Неверные данные о членстве в API')
    await h.finish_case()


async def test_i11_join_clan():
    """Сценарий I11 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a, b)
    state = await h.req('GET', f'/clans/{k}', a)
    h.check(state['current_members'] == 2 and sum((x['user_id'] == h.uid(b) for x in state['members'])) == 1, 'Неверное количество или состав участников')
    h.check((await h.dbuser(b))['clan_id'] == (await h.session(b))['clan_id'] == k, 'Неверные данные о членстве в хранилищах')
    for path in ('/users/me', '/auth/me'):
        h.check((await h.req('GET', path, b))['clan_id'] == k, 'Неверные данные о членстве в API')
    await h.finish_case()


async def test_i12_full_clan():
    """Сценарий I12 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a)
    maximum = await h.DB.fetchval('SELECT max_members FROM clans WHERE id=$1', k)
    for _ in range(maximum - 1):
        await h.req('POST', f'/clans/{k}/join', await h.user())
    before = await h.req('GET', f'/clans/{k}', a)
    r = await h.req('POST', f'/clans/{k}/join', b, 409)
    h.check(r['error'] == 'clan_full', 'Получена неверная ошибка')
    h.check(await h.req('GET', f'/clans/{k}', a) == before, 'Состав участников изменился')
    h.check((await h.dbuser(b))['clan_id'] is None and (await h.session(b))['clan_id'] is None, 'Пользователь B вступил в клан')
    await h.finish_case()


async def test_i13_edit_clan():
    """Сценарий I13 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a, b)
    before = await h.req('GET', f'/clans/{k}', a)
    await h.req('PATCH', f'/clans/{k}', a, json={'description': 'New description'})
    after = await h.req('GET', f'/clans/{k}', b)
    h.check(after['description'] == 'New description', 'Описание клана не обновлено')
    h.check(after['members'] == before['members'] and after['owner_id'] == before['owner_id'], 'Состав клана или его глава изменились')
    h.check(next((x for x in await h.req('GET', '/clans', b) if x['id'] == k))['description'] == after['description'], 'Список кланов не обновлён')
    h.check(await h.DB.fetchval('SELECT description FROM clans WHERE id=$1', k) == after['description'], 'Данные в БД не обновлены')
    await h.finish_case()


async def test_i14_forbidden_edit():
    """Сценарий I14 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a, b)
    before = await h.req('GET', f'/clans/{k}', a)
    r = await h.req('PATCH', f'/clans/{k}', b, 403, json={'description': 'Forbidden'})
    h.check(r['error'] == 'clan_forbidden', 'Неверный код ошибки')
    h.check(await h.req('GET', f'/clans/{k}', a) == before, 'Данные клана изменились')
    h.check(await h.DB.fetchval('SELECT description FROM clans WHERE id=$1', k) == before['description'], 'Данные в БД изменились')
    await h.finish_case()


async def test_i15_transfer_owner():
    """Сценарий I15 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a, b)
    state = await h.req('POST', f'/clans/{k}/transfer', a, json={'nickname': b['user']['nickname']})
    h.check(state['owner_id'] == h.uid(b), 'Неверный глава клана')
    h.check(all((x['is_owner'] == (x['user_id'] == h.uid(b)) for x in state['members'])), 'Неверные признаки главы клана')
    await h.req('PATCH', f'/clans/{k}', b, json={'description': 'New owner'})
    await h.req('PATCH', f'/clans/{k}', a, 403, json={'description': 'Old owner'})
    h.check(await h.DB.fetchval('SELECT owner_id FROM clans WHERE id=$1', k) == h.uid(b), 'Неверный глава клана в БД')
    await h.finish_case()


async def test_i16_leave_clan():
    """Сценарий I16 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    k = await h.clan(a, b)
    await h.req('POST', '/clans/leave', b, 204)
    state = await h.req('GET', f'/clans/{k}', b)
    h.check(state['current_members'] == 1 and state['owner_id'] == h.uid(a), 'Неверный состав клана или его глава')
    h.check(all((x['user_id'] != h.uid(b) for x in state['members'])), 'Пользователь B не удалён')
    h.check((await h.dbuser(b))['clan_id'] is None and (await h.session(b))['clan_id'] is None, 'Данные в хранилищах не обновлены')
    for path in ('/users/me', '/auth/me'):
        h.check((await h.req('GET', path, b))['clan_id'] is None, 'Данные API не обновлены')
    await h.finish_case()


async def test_i17_last_member_leaves():
    """Сценарий I17 из плана интеграционных тестов."""
    a = await h.user()
    k = await h.clan(a)
    before = await h.req('GET', f'/clans/{k}', a)
    h.check(before['owner_id'] == h.uid(a) and before['current_members'] == 1,
            'Изначально клан должен содержать только своего главу')
    await h.req('POST', '/clans/leave', a, 204)
    await h.waitfor(lambda: h.DB.fetchval('SELECT count(*) FROM clans WHERE id=$1', k),
                    lambda remaining: remaining == 0, timeout=3)
    h.check((await h.req('GET', f'/clans/{k}', a, 404))['error'] == 'clan_not_found', 'Получена неверная ошибка')
    h.check(all((x['id'] != k for x in await h.req('GET', '/clans', a))), 'Клан остался в списке')
    h.check(not await h.DB.fetchval('SELECT count(*) FROM clans WHERE id=$1', k), 'Клан остался в БД')
    h.check((await h.dbuser(a))['clan_id'] is None and (await h.session(a))['clan_id'] is None, 'Членство в клане не удалено')
    h.check((await h.req('GET', '/auth/me', a))['clan_id'] is None, 'Данные сеанса в API не обновлены')
    await h.finish_case()
