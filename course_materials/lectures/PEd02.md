---
lesson_id: PEd02
title: "Pocket Assistant — первый Telegram-бот"
module: "PEd — основы промптов"
level: beginner
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEd02. Pocket Assistant — первый Telegram-бот

**Простыми словами:** собрать рабочего AI-бота за вечер, без единой строчки кода.

**О чём:** первый production AI-бот на n8n + OpenAI + Telegram. Узнать что реально сложно в production (спойлер — не LLM).

**Что делал:**
- Поднял Docker + n8n локально (порт 5678)
- Настроил ngrok для публичного webhook
- Подключил BotFather, OpenAI API, Whisper (для голоса)
- Добавил Simple Memory buffer — теперь бот помнит контекст диалога (session key = `chat.id`)

**Артефакт:** `~/Desktop/n8n-pocket-assistant-v2.json`

**Главный инсайт:** узкое место AI-проекта — **не модель, а интеграции**. Вебхуки, авторизация, хранение истории диалога, обработка голоса — вот где большая часть работы.

**Зачем в будущем:** этот же стек — фундамент для Silk Cargo бота. Всё из PEd02 идёт в прод.
