import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


@pytest.mark.requirements('3.1')
async def test_i06_nickname():
    """Сценарий I6 из плана интеграционных тестов."""
    u = await h.user()
    nick = 'Pixel' + h.uuid.uuid4().hex[:10]
    await h.req('PATCH', '/users/me', u, json={'nickname': nick})
    h.check((await h.req('GET', '/users/me', u))['nickname'] == nick, 'Неверное имя в профиле')
    h.check((await h.req('GET', '/auth/me', u))['nickname'] == nick, 'Неверное имя в сеансе')
    h.check((await h.dbuser(u))['nickname'] == (await h.session(u))['nickname'] == nick, 'Неверное имя в БД или кеше')
    l = await h.req('POST', '/lobby', u, 201, json={'mode': 'corridor', 'format': '2p'})
    h.check(l['players'][0]['nickname'] == nick, 'Неверное имя в лобби')
    h.check((await h.raw_lobby(l['id']))['players'][0]['nickname'] == nick, 'Неверное имя в данных лобби в Redis')
    await h.finish_case()


@pytest.mark.requirements('3.1')
async def test_i07_nickname_taken():
    """Сценарий I7 из плана интеграционных тестов."""
    a, b = (await h.user(), await h.user())
    r = await h.req('PATCH', '/users/me', a, 409, json={'nickname': b['user']['nickname']})
    h.check(r['error'] == 'nickname_taken', 'Неверный код ошибки')
    for path in ('/users/me', '/auth/me'):
        h.check((await h.req('GET', path, a))['nickname'] == a['user']['nickname'], 'Имя пользователя A изменилось')
    h.check((await h.dbuser(a))['nickname'] == (await h.session(a))['nickname'] == a['user']['nickname'], 'Данные в хранилищах изменились')
    h.check((await h.dbuser(b))['nickname'] == b['user']['nickname'], 'Данные пользователя B изменились')
    await h.finish_case()


@pytest.mark.requirements('3.1')
async def test_i08_avatar():
    """Сценарий I8 из плана интеграционных тестов."""
    u = await h.user()
    url, data = await h.avatar(u)
    h.check((await h.req('GET', '/users/me', u))['avatar_url'] == url, 'Неверный URL аватара в профиле')
    h.check((await h.dbuser(u))['avatar_url'] == url, 'Неверный URL аватара в БД')
    response = await h.HTTP.get(url)
    h.check(response.status_code == 200 and response.content == data, 'Полученный файл аватара не совпадает с исходным')
    h.check((h.OUT / 'uploads' / 'avatars' / h.Path(url).name).read_bytes() == data, 'Сохранённый файл не совпадает с исходным')
    await h.finish_case()


@pytest.mark.requirements('3.1')
async def test_i09_invalid_avatar():
    """Сценарий I9 из плана интеграционных тестов."""
    u = await h.user()
    url, data = await h.avatar(u)
    files = set((h.OUT / 'uploads' / 'avatars').iterdir())
    r = await h.req('POST', '/users/me/avatar', u, 400, files={'file': ('fake.png', b'text', 'image/png')})
    h.check(r['error'] == 'invalid_avatar', 'Получена неверная ошибка')
    h.check((await h.dbuser(u))['avatar_url'] == url, 'Прежний URL изменился')
    h.check((await h.req('GET', '/users/me', u))['avatar_url'] == url, 'Профиль изменился')
    h.check((await h.HTTP.get(url)).content == data, 'Прежний аватар потерян')
    h.check(set((h.OUT / 'uploads' / 'avatars').iterdir()) == files, 'Сохранён неожиданный файл')
    await h.finish_case()
