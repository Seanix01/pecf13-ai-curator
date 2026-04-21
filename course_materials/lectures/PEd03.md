---
lesson_id: PEd03
title: "Логирование в Google Sheets"
module: "PEd — качество и процесс"
level: beginner
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEd03. Логирование в Google Sheets

**Простыми словами:** каждый AI-сервис должен записывать что спросили и как ответил — иначе нечего улучшать.

**О чём:** логи — это фундамент evals. Нет логов → нет данных → нет уверенности в релизе.

**Что делал:**
- Написал Apple Script Web App (`log-to-sheet.gs`) с `openById`
- Добавил ноды Log Success / Log Error в n8n workflow
- Напоролся на два бага: `getActiveSpreadsheet()` не работает в POST-контексте (фикс через `openById`); `curl -X POST` ломается на 302 redirect (фикс — без `-X POST`)
- Обновил workflow до `v3-with-logging`

**Артефакты:**
- `~/Desktop/n8n-pocket-assistant-v3-with-logging.json`
- `~/Desktop/log-to-sheet.gs`

**Главный инсайт:** Google Sheets — **самый дешёвый способ собрать evals-датасет** до того как будет нормальная дев-инфра. В AI-проекте это первое что должно быть готово.

**Зачем в будущем:** любой мой AI-проект начинается с логирования. Это нулевой шаг.
