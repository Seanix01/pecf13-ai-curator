---
lesson_id: PEd07
title: "Vertex AI — облачный deployment"
module: "PEd — инфраструктура"
level: advanced
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEd07. Vertex AI — облачный deployment

**Простыми словами:** как развернуть open-source LLM на облаке Google — и при этом не потерять все деньги.

**О чём:** deployment open-source модели на GCP Vertex AI, сравнение с локальной версией той же модели, экономия на cleanup.

**Что делал:**
- Активировал GCP free trial ($300), создал проект `ped07-vertex`
- Через Model Garden → Fast Deployment поднял **Gemma 3 4B** (ту же, что в PEd06)
- Напоролся на Permission denied (биллинг не подхватился к новому проекту) → привязал вручную
- Протестировал 5 промптами через Test your model (chatCompletions format)
- **Удалил endpoint сразу после теста** (~$0.70/час, иначе $17/сутки просто так)
- Сравнил cloud vs local Gemma 3 4B на одинаковых промптах

**Артефакты:**
- `~/Desktop/PEd07-cloud/HOMEWORK-ANSWER.md` + `.docx`
- `~/Desktop/PEd07-cloud/responses.md` (5 тестов с метриками)
- `~/Desktop/PEd07-cloud/screenshots/` (04 PNG)
- `~/Desktop/PEd07-cloud/cleanup-card-and-project.md` (как удалить проект и карту)

**Три инсайта:**

1. **Биллинг капает с момента деплоя, не с первого запроса.** Забыл удалить endpoint — теряешь $17 в сутки впустую. *Правило:* удалять ресурсы сразу после тестов.
2. **Cloud vs local на одной модели — сопоставимое качество.** Cloud выигрывает **в скейле** (параллельные запросы, autoscaling), не в качестве ответов.
3. **Self-bias модели:** я спросил fine-tuned модель какая LLM лучше. Она выбрала себя. Модель — плохой арбитр «я vs конкурент», нужен внешний eval.

**Зачем в будущем:** Vertex — для B2B-клиентов с compliance (SLA, приватный VPC). Для личных ботов — OpenAI API или локалка, дешевле и проще.
