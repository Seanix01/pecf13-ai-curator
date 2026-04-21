---
lesson_id: PEd09
title: "Fine-tuning — практика (OpenAI)"
module: "PEd — инфраструктура"
level: advanced
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEd09. Fine-tuning — практика (OpenAI)

**Простыми словами:** научил GPT-4.1-mini отвечать как оператор Silk Cargo.

**О чём:** практический fine-tuning через OpenAI cloud. SFT, DPO, Reinforcement FT — какой когда.

**Что делал:**
- Выбрал **Silk Cargo customer support** (контраст к PEd08 — другой проект, другой метод)
- Сформулировал задачу: формат ответа (подтверждение → суть → CTA), таблица недопустимых ошибок с критичностью
- Выбрал метод: **Supervised Fine-Tuning** — есть готовые эталонные ответы от операторов
- Написал 12 примеров датасета в OpenAI messages format (ру + каз: расчёты, таможня, перенаправление на оператора)
- Выбрал модель: **gpt-4.1-mini** — баланс цена/качество, ~$17/мес на 10 000 запросов vs $4000 за 5 операторов
- План evals: baseline gpt-4.1-mini без FT + ROUGE + exact-match цифр + LLM-as-judge + human eval на 5 реальных клиентах
- Guard-метрики: «ноль галлюцинаций цифр», ≤5% ложных escalations

**Артефакт:** `~/Desktop/PEd09-openai-finetuning/HOMEWORK-ANSWER.md` + `.docx`

**Главный инсайт:** **SFT vs DPO vs RFT — не про «что круче», а про данные, которые у тебя есть.**
- SFT: нужны пары (prompt, ideal answer) — такие есть почти всегда
- DPO: нужны тройки (prompt, chosen, rejected) — редко есть
- RFT: нужны задачи с verifiable reward — для math/code, не для support

**Зачем в будущем:** план на Silk Cargo — собрать 300-500 пар из архива поддержки и запустить SFT. Экономика сходится даже на малом трафике.


## PEl-трек: экосистема LangChain
