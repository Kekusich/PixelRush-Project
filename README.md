Локальный запуск:
- Создать виртуальное окружение python 3.15 для проекта командой в консоли: 
```bash
python -m venv .venv
```

- Активировать созданное виртуальное окружение командой в консоли:
```bash
.venv\Scripts\activate
```

- Установить для виртуального окружения все необходимые для проекта зависимости:
```bash
pip install -r requirements.txt
```

- Запустить Docker Desktop и поднять контейнеры:
```bash
docker-compose up -d
```

- Запустить src/main.py, документация API открывается через http://localhost:8000/docs

- Запустить src/flet_client/main.py