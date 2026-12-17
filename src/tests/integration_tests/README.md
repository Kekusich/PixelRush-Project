## Запуск

Из корня проекта в PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest pytest-asyncio
.\.venv\Scripts\python.exe -m pytest -c src/tests/integration_tests/pytest.ini src/tests/integration_tests -v
```

Тесты создают отдельные временные контейнеры `pixelrush-integration-pg` и `pixelrush-integration-redis`, используют порты 15432, 16379 и 18000 и удаляют контейнеры после завершения. Установленные контейнеры с этими именами не переиспользуются. Для тестов нужны Docker Desktop и образы `postgres:16`, `redis:7`.

```powershell
docker rm -f -v pixelrush-integration-pg pixelrush-integration-redis
```
