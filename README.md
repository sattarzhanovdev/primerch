# Product Visualizer (FastAPI + Rendering Engine)

Минимальный каркас проекта по `skill.md`: каталог товаров/вариантов, зоны нанесения, загрузка логотипа, realtime preview (PNG), сохранение дизайнов.

## Быстрый старт (dev)

1) Создать окружение и поставить зависимости:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
```

2) Запуск:

```bash
uvicorn app.main:app --reload --port 8000
```

3) Открыть тестовый UI:

`http://localhost:8000/`

## ENV

- `DATABASE_URL` (по умолчанию `sqlite:///./media/app.db`)
- `MEDIA_ROOT` (по умолчанию `./media`)
- `API_KEY` (если задан, защищает `/admin/*` через `X-API-Key`)
- `SEED_DEMO` (по умолчанию `true`) — автосоздание demo-футболки/варианта/зоны при пустой БД

## Реализм “как в Photoshop”

Фото одной футболки недостаточно: в PSD-мокапах обычно есть карты для искривления и света. Проект поддерживает 4 карты на вариант:

- `mask` — белое печатается, чёрное прозрачно
- `displacement` — 128 = нейтрально (как displacement map)
- `shadow` — карта теней (умножение)
- `highlight` — карта бликов (screen)

Загрузка карт (если `API_KEY` не задан, админ-роуты открыты для локальной разработки):

```bash
curl -X POST http://127.0.0.1:8000/api/admin/variants/<VARIANT_ID>/assets \
  -F kind=displacement -F file=@displacement.png
curl -X POST http://127.0.0.1:8000/api/admin/variants/<VARIANT_ID>/assets \
  -F kind=shadow -F file=@shadow.png
curl -X POST http://127.0.0.1:8000/api/admin/variants/<VARIANT_ID>/assets \
  -F kind=highlight -F file=@highlight.png
curl -X POST http://127.0.0.1:8000/api/admin/variants/<VARIANT_ID>/assets \
  -F kind=mask -F file=@mask.png
```

## Docker (опционально)

`docker/docker-compose.yml` поднимает Postgres + Redis + API (для API нужно собрать образ).
