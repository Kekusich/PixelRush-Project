import pytest


from . import support as h


pytestmark = [pytest.mark.integration, pytest.mark.asyncio(loop_scope="session")]


@pytest.mark.requirements('1.1', '1.3')
async def test_i01_registration():
    """Сценарий I1 из плана интеграционных тестов."""
    u = await h.user('player1@example.com')
    p, s = (await h.req('GET', '/users/me', u), await h.req('GET', '/auth/me', u))
    h.check(p['id'] == s['user_id'] == h.uid(u), 'Идентификаторы не совпадают')
    row = await h.dbuser(u)
    h.check(row['password'] != h.PW and row['password'].startswith('$argon2'), 'Пароль не хеширован')
    h.check((await h.session(u))['user_id'] == h.uid(u), 'Сеанс отсутствует в Redis')
    key = 'session:' + h.hashlib.sha256(u['session_token'].encode()).hexdigest()
    h.check(await h.R.ttl(key) > 0, 'У сеанса нет срока действия')
    h.check(await h.DB.fetchval("SELECT count(*) FROM users WHERE email='player1@example.com'") == 1, 'Создан дубликат пользователя')
    await h.finish_case()


@pytest.mark.requirements('1.2')
async def test_i02_duplicate_email():
    """Сценарий I2 из плана интеграционных тестов."""
    email = f'dup{h.uuid.uuid4().hex}@example.com'
    await h.user(email)
    n, sessions = (await h.DB.fetchval('SELECT count(*) FROM users'), await h.R.keys('session:*'))
    c = h.ApiClient()
    try:
        try:
            await c.post('/auth/register', json={'email': email.upper(), 'password': h.PW})
            raise AssertionError('Повторная регистрация разрешена')
        except h.ApiError as e:
            h.check(e.status_code == 409, str(e))
        r = await h.req('POST', '/auth/register', status=409, json={'email': email, 'password': h.PW})
        h.check(r['error'] == 'email_taken', 'Неверный код ошибки')
        h.check(await h.DB.fetchval('SELECT count(*) FROM users') == n, 'Создан лишний пользователь')
        h.check(set(await h.R.keys('session:*')) == set(sessions), 'Создан лишний сеанс')
    finally:
        await c.close()
    await h.finish_case()


@pytest.mark.requirements('2.1', '2.2')
async def test_i03_login():
    """Сценарий I3 из плана интеграционных тестов."""
    u = await h.user()
    n = await h.DB.fetchval('SELECT count(*) FROM users')
    login = await h.req('POST', '/auth/login', json={'email': u['user']['email'], 'password': h.PW})
    c = h.ApiClient()
    try:
        c.set_token(login['session_token'])
        h.check((await c.get('/users/me'))['id'] == h.uid(u), 'Получен неверный профиль')
        h.check((await h.session(login))['user_id'] == h.uid(u), 'После входа не создан сеанс')
        h.check(await h.DB.fetchval('SELECT count(*) FROM users') == n, 'Создан лишний пользователь')
    finally:
        await c.close()
    await h.finish_case()


@pytest.mark.requirements('2.1', '2.2')
async def test_i04_wrong_password():
    """Сценарий I4 из плана интеграционных тестов."""
    u = await h.user()
    before = set(await h.R.keys('session:*'))
    c = h.ApiClient()
    payload = {'email': u['user']['email'], 'password': 'WrongPass123'}
    try:
        try:
            await c.post('/auth/login', json=payload)
            raise AssertionError('Неверный пароль принят')
        except h.ApiError as e:
            h.check(e.status_code == 401 and bool(e.detail), 'Неверная ошибка ApiError')
        h.check((await h.req('POST', '/auth/login', status=401, json=payload))['error'] == 'invalid_credentials', 'Неверный код ошибки')
        h.check(set(await h.R.keys('session:*')) == before, 'Создан лишний сеанс')
    finally:
        await c.close()
    await h.finish_case()


@pytest.mark.requirements('2.3', '2.4')
async def test_i05_logout():
    """Сценарий I5 из плана интеграционных тестов."""
    u = await h.user()
    await h.req('POST', '/auth/logout', u, 204)
    h.check(await h.session(u) is None, 'Сеанс не удалён')
    await h.req('GET', '/users/me', u, 401)
    ws = await h.connect(u)
    try:
        await ws.recv()
        raise AssertionError('WebSocket-подключение после выхода разрешено')
    except h.websockets.ConnectionClosed as e:
        h.check(e.rcvd.code == 4003, f'Код закрытия соединения: {e.rcvd}')
    await h.finish_case()
