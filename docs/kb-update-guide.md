# Как обновить базу знаний куратора

Пошаговый процесс для добавления нового урока, лекции или FAQ.

## Что где лежит

```
course_materials/
├── lectures/
│   ├── PEd01.md
│   ├── PEd02.md
│   └── ...
├── faq.json
├── schedule.json
└── assignments.json
```

Куратор индексирует `lectures/*.md` + `faq.json`. Файлы `schedule.json` и `assignments.json` используются в `/schedule` и `/lesson/{id}` эндпоинтах как LMS-имитация и **не индексируются** — они не являются знаниями, это оперативные данные.

## Сценарий 1 — добавить новый урок

Пример: вышел новый урок `PEcf14. Production monitoring`.

### Шаг 1. Создать файл лекции

```bash
vim course_materials/lectures/PEcf14.md
```

Контент (YAML frontmatter обязателен):

```markdown
---
lesson_id: PEcf14
title: "Production monitoring"
module: "PEcf — фриланс-практика"
level: advanced
source: zerocoder/pecf14
type: lecture
---

# PEcf14. Production monitoring

**Простыми словами:** как смотреть, что бот не упал ночью, и реагировать на ошибки до того, как клиент начнёт жаловаться.

**О чём:** ...

**Что делал:**
- ...
```

**Важно:**
- `lesson_id` — уникальный идентификатор (`PEcf14`, `PEl07` и т.п.)
- `level` — `beginner` / `intermediate` / `advanced`. Влияет на фильтрацию в RAG.
- `module` — текстовое название трека (важно для группировки в dashboard).
- `source` и `type` — произвольные, для метаданных.

### Шаг 2. Пересобрать индекс

```bash
source venv/bin/activate
python -m backend.build_index
```

Ожидаемый вывод:

```
Loading lectures from course_materials/lectures
  57 chunks from lectures       ← было 56, стало 57 → новый урок разбился на чанки
Loading FAQ from ...
  77 total items
Embedding 77 items...
Saved data/faiss_index.bin (...KB)
```

### Шаг 3. Перезапустить backend

Если запущен локально — `pkill -f uvicorn` + снова `uvicorn backend.app:app ...`.

Если на Render — `git add data/ course_materials/ && git commit && git push`. Render сам пересоберёт Docker-образ за ~4 минуты.

### Шаг 4. Проверить

```bash
curl -X POST http://localhost:8003/ask \
  -H "Content-Type: application/json" \
  -d '{"message":"Что нового в PEcf14?","student_level":"advanced"}'
```

В ответе должны быть ссылки на `PEcf14` в `sources`.

---

## Сценарий 2 — добавить FAQ-запись

Открыть `course_materials/faq.json`, добавить элемент в массив:

```json
{
  "question": "Что такое Prometheus?",
  "answer": "Prometheus — опенсорс-система мониторинга, собирает метрики с вашего сервиса по pull-схеме. В курсе разбирается в PEcf14.",
  "module": "PEcf",
  "level": "advanced"
}
```

**Поля:** `question`, `answer` обязательны. `module` / `level` — опциональны, но улучшают фильтрацию.

Далее шаги 2–4 как выше (пересобрать индекс → перезапустить → проверить).

---

## Сценарий 3 — добавить новый трек в расписание

Открыть `course_materials/schedule.json`, добавить объект в `modules`:

```json
{
  "module_id": "PEops",
  "name": "Prompt Engineering Operations",
  "description": "Новый трек про прод-эксплуатацию ботов",
  "weeks": [14, 15, 16],
  "lessons": [
    {"lesson_id": "PEops01", "deadline": "2026-06-01", "topic": "Observability"},
    {"lesson_id": "PEops02", "deadline": "2026-06-08", "topic": "Alerting"}
  ]
}
```

Этот файл **не требует пересборки индекса** — он читается эндпоинтами напрямую при каждом запросе.

Аналогично — обновить `assignments.json`.

---

## Сценарий 4 — массовый импорт уроков (если их 50+)

Написать скрипт в `scripts/bulk_import.py`:

```python
import json
from pathlib import Path

SOURCE = Path("./obsidian_export.json")  # свой экспорт
TARGET = Path("course_materials/lectures")

data = json.loads(SOURCE.read_text())
for lesson in data:
    frontmatter = (
        f"---\n"
        f"lesson_id: {lesson['id']}\n"
        f"title: \"{lesson['title']}\"\n"
        f"module: \"{lesson['module']}\"\n"
        f"level: {lesson['level']}\n"
        f"type: lecture\n"
        f"---\n\n"
    )
    (TARGET / f"{lesson['id']}.md").write_text(frontmatter + lesson["content"])
```

Затем `python -m backend.build_index`. Индекс пересчитается полностью — это нормально для батчевого обновления.

---

## Когда пересобирать индекс

**Нужно:**
- Добавлен/удалён файл в `lectures/`
- Изменён `faq.json`
- Изменились метаданные уроков (level, module)

**Не нужно:**
- Изменён `schedule.json` или `assignments.json`
- Изменён `backend/prompts.py` (промпт куратора)
- Изменён код backend

---

## Что с кешем при обновлении базы

В текущей версии in-memory LRU кеш **не сбрасывается автоматически** при обновлении индекса. Это значит, что студент, задавший вопрос до обновления, может получить старый ответ из кеша.

**Решение для прода:**

```python
# В backend/app.py добавить:
@app.post("/admin/clear-cache")
async def clear_cache(x_admin_token: str = Header(...)):
    _require_admin(x_admin_token)
    cache.clear()
    return {"status": "cleared"}
```

Либо перезапускать backend при каждом обновлении базы (на Render это делается автоматически при `git push`).

---

## Как понять, что база знаний «устарела»

В `/admin/stats` смотреть на **`avg_retrieval_distance`**. Если он растёт:
- было 0.7 → стало 1.2 → значит студенты задают вопросы, на которые нет прямых ответов в базе → **пора пополнять**

Также в `/admin/logs` искать записи, где `top_distance > 1.3` — это плохо покрытые темы.

**Процесс:**
1. Раз в неделю открывать dashboard
2. Смотреть топ-10 запросов с высоким `top_distance`
3. Для каждого — либо добавить FAQ-запись (быстро), либо полноценный урок (долго)
4. Пересобрать индекс → сбросить кеш

Это и есть **продуктовый цикл развития куратора**.
