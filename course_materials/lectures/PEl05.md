---
lesson_id: PEl05
title: "Интеграция LangFlow/LangChain с n8n"
module: "PEl — LangChain экосистема"
level: intermediate
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEl05. Интеграция LangFlow/LangChain с n8n

**Простыми словами:** наконец склеил два стека, которые до этого жили по отдельности: n8n из PEd02-05 (Telegram-бот) и LangFlow из PEl03 (классификатор Silk Cargo). Получил работающий пайплайн Telegram → n8n → LangFlow API → роутинг обратно в Telegram.

**О чём:** когда все интеллектуальные части в LangFlow/LangChain, а n8n — оркестратор (triggers, routing, integrations, logs). Правила защиты API-ключа. Как выглядит n8n-воркфлоу, который зовёт LangFlow-flow через `/api/v1/run/{flow_id}`.

**Что делал:**
- Взял классификатор обращений из PEl03 (flow_id=`adc595ed7ac54ca78786dba92e22939d`, работает на LangFlow :7860)
- Спроектировал два варианта архитектуры одного и того же сценария:
  - **A. Всё в n8n** — AI Agent node + tools + memory прямо в воркфлоу
  - **B. Split (выбрал)** — n8n оркестратор + LangFlow как отдельный HTTP-сервис
- Собрал production-ready n8n workflow JSON (8 нод): Telegram Trigger → HTTP POST в LangFlow → Code (JSON.parse envelope) → Switch по `suggested_action` → три Telegram-ветки (faq_bot / operator / manager) + параллельная нода лога в Google Sheets
- API ключ LangFlow — в env n8n (`{{ $env.LANGFLOW_API_KEY }}`), не в теле воркфлоу
- Нарисовал схему обоих вариантов через Graphviz (compare-plot)
- Написал curl-демо эквивалентного запроса с разбором envelope через `jq`

**Артефакты:**
- `~/Desktop/PEl05-n8n-langflow-integration/HOMEWORK-ANSWER.md/.docx` (163 КБ с embedded-скринами)
- `~/Desktop/PEl05-n8n-langflow-integration/n8n-workflow.json` — готовый к импорту
- `~/Desktop/PEl05-n8n-langflow-integration/screenshots/architecture.png` + `api-call-live.png`

**Главный инсайт (ценность урока в одной фразе):**

**n8n и LangFlow/LangChain не конкурируют за один слот — они занимают разные роли. Граница между ними проходит по контракту на входе/выходе.**

- **n8n — это «где и когда»**: триггеры, switch, уведомления, ретраи, таймауты, лог.
- **LangFlow — это «как думать»**: system prompt, модель, цепочка reasoning, tools.

Контракт на границе (в моём случае — строгий JSON-классификатор из PEl03) делает связку устойчивой к изменениям:
- Редактирую промпт в LangFlow → API не меняется → n8n не надо трогать.
- Меняю модель (gpt-4o-mini → локальная Mistral FT) → API не меняется → n8n не надо трогать.
- Добавляю новый клиент (веб-чат, CRM, мобильное) → новый n8n-воркфлоу, тот же LangFlow-flow → no duplicate intelligence.

**Второй инсайт — Вариант A оправдан только на старте:**

«Всё в n8n» проще операционно (один сервис, один лог, один деплой), но уже на первой же итерации промпта начинаешь страдать: textarea в n8n без подсветки, без Playground, без экспорта в git-дифф. Как только классификатор или агент становится нетривиальным — вынос в отдельный LangFlow окупается за 1-2 итерации промпта.

**Третий инсайт — передавай на границе минимум:**

В Body HTTP-запроса к LangFlow передаю **только текст сообщения**, а Telegram-специфику (chat_id, user_id, message_id) оставляю в n8n. Классификатор не должен знать про Telegram — тогда тот же flow работает и для веб-чата, и для email-обращений без изменений.

**Zeitgeist:** это первый урок, где я **действительно собрал компонент прода** Silk Cargo — не прототип ради прототипа, а pipeline, который можно включить завтра (Telegram webhook + LangFlow + Google Sheets лог). Осталось поднять n8n в Docker на VPS, настроить env переменные, импортировать `n8n-workflow.json`.

**Зачем в будущем:**
- Этот же split-паттерн беру для CRM учителей: n8n (Kundelik webhook, user routing) + LangFlow (RAG-методист из PEl01).
- Экспорт `.flow`-файлов в git — стандарт для всех LangFlow-проектов (версионирование промптов).
- API-ключи LangFlow — в env-переменных + ротация раз в 3 месяца, не в теле воркфлоу.
