---
lesson_id: PEd08
title: "Fine-tuning — теория"
module: "PEd — инфраструктура"
level: advanced
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEd08. Fine-tuning — теория

**Простыми словами:** как учить модель под свой домен, если обычного промпта недостаточно.

**О чём:** обзор методов дообучения — Full FT, LoRA, QLoRA, Adapters, RLHF. Выбор метода под конкретный кейс.

**Что делал:**
- Выбрал кейс: **AI-ассистент для казахстанского учителя** (часть моего CRM)
- Сравнил Mistral 7B / Llama 3.1 8B / Gemma / Qwen → выбрал **Mistral 7B Instruct v0.3** (Apache 2.0, хороший русский, не раздут)
- Выбрал метод: **QLoRA** (4-bit NF4 + LoRA rank 16 alpha 32) — единственный, что влезает в M4 Pro 24GB
- Написал 10 примеров датасета в ChatML формате (ру + каз: планы уроков, Kundelik, НОБД)
- Расписал гиперпараметры с обоснованием (lr=2e-4, cosine, 3 epochs, bf16, paged_adamw_8bit)
- Оценка ресурсов: локально vs Colab vs Vertex
- План evals: perplexity + ROUGE + LLM-as-judge (Claude) + human eval на 10 учителях

**Артефакт:** `~/Desktop/PEd08-fine-tuning/HOMEWORK-ANSWER.md` + `.docx`

**Главный инсайт:** **fine-tuning меняет поведение и язык, RAG добавляет знания — это разные инструменты, часто используются вместе.**
- Приказы МОН (часто меняются) → RAG
- Стиль и терминология учителя → fine-tuning

**Зачем в будущем:** QLoRA — план следующего спринта CRM учителей. Когда соберу 1000 пар вопрос-ответ от реальных учителей — запускаю обучение.
