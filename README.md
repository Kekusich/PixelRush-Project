# СЕРВЕР
## Локальный запуск:
- Создать виртуальное окружение python 3.15 для проекта командой в консоли: 
```bash
python -m venv .venv
```

- Активировать созданное виртуальное окружение:
```bash
.venv\Scripts\activate
```

- Установить для виртуального окружения все необходимые для проекта зависимости:
```bash
pip install -r requirements.txt
```

- Запустить Docker Desktop и поднять БД:
```bash
docker compose up -d postgres redis
```

- Запустить сервер, документация API открывается через http://localhost:8000/docs:
```bash
python src/main.py
```

## Запуск для разработки с --reload:
- Запустить Docker Desktop и собрать (если делаете это первый раз или были изменения в requirements.txt или Dockerfile):
```bash
docker compose up -d --build
```

- Иначе:
```bash
docker compose up -d
```

Возьмется файл docker-compose.override.yml

Все изменения в коде будут подхватываться автоматически, не нужно каждый раз перезапускать контейнер

## Запуск как прод:
- Запустить Docker Desktop и явно указать docker-compose.yml:
```bash
docker compose -f docker-compose.yml up -d (--build)
```

# КЛИЕНТ
- Создать виртуальное окружение python 3.15 для проекта командой в консоли: 
```bash
python -m venv .venv
```

- Активировать созданное виртуальное окружение:
```bash
.venv\Scripts\activate
```

- Установить для виртуального окружения все необходимые для проекта зависимости:
```bash
pip install -r requirements.txt
```

- Запустить клиент:
```bash
python src/flet_client/main.py
```