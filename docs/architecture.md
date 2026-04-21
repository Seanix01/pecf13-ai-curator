# Архитектура AI-куратора

## Обзор

```
 ┌──────────────────────────────────────────────────────────┐
 │  Streamlit UI (8501)                                      │
 │  ────────────────────                                      │
 │  - main.py  — чат с куратором, выбор уровня/фильтра       │
 │  - dashboard.py — аналитика, графики, таблица логов        │
 └────────────┬────────────────────────────────┬─────────────┘
              │ POST /ask                        │ GET /admin/*
              ▼                                  ▼
 ┌──────────────────────────────────────────────────────────┐
 │  FastAPI backend (8003)                                   │
 │  ─────────────────────                                    │
 │  POST /ask   — RAG + few-shot + генерация + логирование   │
 │  GET  /health                                              │
 │  GET  /schedule, /lesson/{id}  — LMS-имитация              │
 │  GET  /admin/stats, /admin/logs — метрики (за токеном)    │
 └────┬─────────────┬─────────────┬────────────┬────────────┘
      │             │             │            │
      ▼             ▼             ▼            ▼
 ┌────────┐ ┌─────────────┐ ┌──────────┐ ┌──────────┐
 │  LRU   │ │  SQLite     │ │  FAISS   │ │  OpenAI  │
 │  cache │ │  logs.db    │ │  index   │ │  API     │
 │  (mem) │ │             │ │          │ │          │
 └────────┘ └─────────────┘ └──────────┘ └──────────┘
```

## Потоки данных

### 1. Индексация (одноразово, при обновлении курса)

```
course_materials/lectures/*.md  ──┐
course_materials/faq.json        ──┤
                                   │
                                   ▼
                          backend/build_index.py
                                   │
                          ┌────────┴────────┐
                          │ Разбить на      │
                          │ чанки (1500ch)  │
                          └────────┬────────┘
                                   ▼
                       OpenAI embeddings API
                       (text-embedding-3-small)
                                   │
                                   ▼
                       FAISS IndexFlatL2
                                   │
                                   ▼
                       data/faiss_index.bin
                       data/metadata.npy
```

**Метаданные каждого чанка:** `lesson_id`, `module`, `title`, `level`, `type`, `chunk_idx`, `text`.

### 2. Ответ на вопрос (на каждом запросе)

```
Студент → POST /ask {message, student_level, module_filter, history}
                              │
                              ▼
         ┌────────────────────┴────────────────────┐
         │ Нормализация + SHA-256 ключ              │
         │ (уровень + текст → разный кеш для        │
         │  beginner и advanced)                    │
         └────────────────────┬────────────────────┘
                              │
                  ┌───────────┴───────────┐
                  ▼                        ▼
             cache.get()               cache miss
                  │                        │
            hit ──┘                        ▼
                  │             OpenAI embeddings API
                  │                        │
                  │                        ▼
                  │             FAISS search (top_k, +filters)
                  │                        │
                  │                        ▼
                  │             Собрать context
                  │                        │
                  │                        ▼
                  │             Системный промпт (с few-shot
                  │             + адаптацией под уровень)
                  │                        │
                  │                        ▼
                  │             OpenAI chat completion
                  │                        │
                  │             ┌──────────┘
                  ▼             ▼
                  │          cache.set()
                  │
                  └─────────┬──────────────┐
                            ▼              ▼
                       db.log()    AskResponse JSON
                                   (answer + sources)
```

### 3. Метрики

SQLite `/tmp/curator_logs.db` → агрегаты (total, cache hit rate, avg latency, p95, avg retrieval distance) → `/admin/stats` → Streamlit dashboard.

## Ключевые компоненты

| Файл | Назначение |
|---|---|
| `backend/app.py` | FastAPI роутер, 7 эндпоинтов |
| `backend/rag.py` | Загрузка индекса, chunking, поиск с фильтрами |
| `backend/build_index.py` | Построение FAISS из `course_materials/` |
| `backend/prompts.py` | Системный промпт + 6 few-shot примеров |
| `backend/lms_stub.py` | Чтение `schedule.json`, `assignments.json` |
| `backend/db_logger.py` | SQLite-лог запросов + агрегаты |
| `backend/cache.py` | In-memory LRU-кеш ответов |
| `streamlit_app/main.py` | Чат-UI с sidebar настройками |
| `streamlit_app/dashboard.py` | Dashboard с plotly-графиками |

## Почему такие решения

**FAISS, а не Chroma/Pinecone.** 76 чанков — крошечный объём, где любая векторная БД работает за миллисекунды. FAISS не требует отдельного сервиса, живёт файлом на диске, устанавливается через pip. Для 10К+ документов имеет смысл Chroma или Qdrant, но тут оверкилл.

**SQLite, а не Postgres.** Логи нужны для self-monitoring и демо-аналитики, не для транзакционной нагрузки. SQLite даёт те же SELECT-запросы с WHERE и индексами, но без отдельного сервера. При переезде в прод с 1000+ req/min мигрирую на Neon Postgres (1 SQL-alter, схема совместима).

**In-memory cache, а не Redis.** Один инстанс Streamlit + один backend → in-memory живёт столько, сколько backend. При рестарте сбрасывается — и это нормально для учебного проекта. В продакшене = Upstash Redis.

**Streamlit, а не React/Next.js.** ТЗ явно разрешает Streamlit или Jupyter. Streamlit даёт UI + dashboard на одном стеке, без фронт-билда и webpack. Для полного продакшна-продукта React+Tailwind был бы красивее — но это удвоило бы время.

**Не LangChain.** Достаточно 50 строк RAG-кода вручную: embed → FAISS search → составить prompt → OpenAI call. LangChain добавил бы зависимостей, абстракций и неявных вызовов ради той же цели.

## Что можно улучшить (не делал в рамках учебного проекта)

- **Re-ranking** top-10 через отдельную модель для повышения качества (cohere-rerank или cross-encoder)
- **Streaming** ответа — текст появляется по токенам
- **Metadata filter в FAISS через IVF-индекс** (сейчас фильтр in-Python)
- **Аутентификация студента** (OAuth через LMS)
- **Персональная история** на стороне бэка (сейчас только в session_state Streamlit)
- **A/B-тесты промптов** через эксперимент-флаги

Эти пункты — upsell-опции, если проект пойдёт клиенту.
