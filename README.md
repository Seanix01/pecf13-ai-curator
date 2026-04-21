# AI-куратор курса Zerocoder (PEcf13)

**Capstone проект курса Prompt Engineering 3.0** — AI-куратор, который помогает студентам ориентироваться в материалах курса.

**Мета-проект:** AI-куратор для курса, на котором учились делать AI-куратора. База знаний = 20 моих конспектов уроков (PEd / PEl / PEcf треки) + 20 FAQ.

## Фичи

- **RAG** по конспектам курса (FAISS + OpenAI embeddings, 76 чанков)
- **Адаптация уровня** — beginner (с вводными) / advanced (сразу к сути)
- **Фильтр по треку** — `PEd`, `PEl`, `PEcf` или без фильтра
- **Границы куратора** — не ставит оценки, не меняет расписание, не выдумывает уроки (6 few-shot примеров + 4 жёстких «НИКОГДА»)
- **Память диалога** — последние 6 реплик отправляются в backend
- **LMS-stub** — `/schedule` и `/lesson/{id}` читают fake-JSON
- **Логи + метрики** — SQLite с agg endpoints `/admin/stats`, `/admin/logs`
- **Dashboard** — Streamlit-страница с Plotly-графиками (топ-10 уроков, cache hit rate, avg latency, распределение по уровням)

## Архитектура

```
Streamlit UI (main + dashboard)
      │ POST /ask, GET /admin/*
      ▼
FastAPI backend
      ├─ LRU cache
      ├─ FAISS (76 chunks, metadata-filtered)
      ├─ OpenAI gpt-4o-mini + text-embedding-3-small
      ├─ SQLite logger
      └─ LMS stub (schedule.json, assignments.json)
```

Подробнее: [`docs/architecture.md`](docs/architecture.md)

## Локальный запуск

```bash
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env  # заполнить OPENAI_API_KEY и ADMIN_TOKEN

python -m backend.build_index  # строит FAISS индекс из course_materials/

# Backend
uvicorn backend.app:app --host 127.0.0.1 --port 8003

# UI (2 разных терминала)
BACKEND_URL=http://127.0.0.1:8003 streamlit run streamlit_app/main.py
BACKEND_URL=http://127.0.0.1:8003 streamlit run streamlit_app/dashboard.py --server.port 8502
```

## Deploy

**Backend — Render.com:**
1. Blueprint → connect this repo → Render видит `render.yaml`
2. Ввести `OPENAI_API_KEY` и `ADMIN_TOKEN` в env vars (помечены `sync: false`)
3. Apply → деплой ~5 мин

**Streamlit UI — Streamlit Community Cloud** (free):
1. share.streamlit.io → New app → connect this repo
2. Main file path: `streamlit_app/main.py`
3. В Secrets: `BACKEND_URL="https://pecf13-ai-curator.onrender.com"`
4. Deploy → URL `<app>.streamlit.app`

Для dashboard — отдельный app с `streamlit_app/dashboard.py`.

## Документация

- [`docs/architecture.md`](docs/architecture.md) — архитектура + диаграммы + обоснование технических решений
- [`docs/prompts-design.md`](docs/prompts-design.md) — системный промпт куратора
- [`docs/fewshot-examples.md`](docs/fewshot-examples.md) — 10 примеров (5 ✓ + 5 ✗)
- [`docs/kb-update-guide.md`](docs/kb-update-guide.md) — как пополнять базу знаний

## Лицензия

Учебный проект, свободен для модификации.
