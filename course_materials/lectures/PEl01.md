---
lesson_id: PEl01
title: "Введение в LangChain"
module: "PEl — LangChain экосистема"
level: intermediate
source: obsidian/Prompt Engineering Курс
type: lecture
---

# PEl01. Введение в LangChain

**Простыми словами:** как перестать писать каждый раз с нуля «как достать документы → передать в LLM → получить ответ» — LangChain даёт готовые блоки.

**О чём:** LangChain — фреймворк, который даёт стандартные компоненты для сборки LLM-приложений: Document Loaders, Vector Stores, Retrievers, Chains, Agents, LCEL.

**Что делал:**
- Выбрал сценарий: **RAG для методиста-помощника учителя РК** — поиск ответов по нормативным документам МОН (ТУП, ГОСО, приказы)
- Спроектировал все слои пайплайна:
  - **Document Loaders (5 источников):** PDF ТУП → `PyPDFLoader`, HTML приказов → `WebBaseLoader`, OCR учебников → `PyMuPDFLoader`, Excel → `UnstructuredExcelLoader`, DOCX → `Docx2txtLoader` + enrichment метадатой (subject, grade, document_type, date_issued)
  - **Vector Store:** ChromaDB (dev) + pgvector (prod, compliance для 152-ФЗ РК), embeddings через multilingual-e5-large (локально, т.к. данные учеников)
  - **Retriever-пайплайн:** hybrid search (Chroma semantic + BM25 sparse + Reciprocal Rank Fusion) → `ContextualCompressionRetriever` с CohereRerank top_n=5 → `ChatPromptTemplate` → `ChatOpenAI` → `StrOutputParser`
- Разобрал разницу Chain vs Agent, выбрал Chain для MVP
- Сравнил LangChain vs n8n по 8 требованиям
- Разобрал какие проблемы RAG решает (галлюцинации, актуальность, верифицируемость, мультиязычность)

**Артефакт:** `~/Desktop/PEl01-langchain-intro/HOMEWORK-ANSWER.md` + `.docx`

**Главный инсайт:** **самый важный компонент LangChain для моего сценария — это Retriever + hybrid search + reranker.** Не LLM, не чейны, не агенты. Потому что качество RAG = качество retriever’а, остальное — «обёртка».

**Зачем в будущем:** этот же пайплайн переношу в LangFlow в PEl02, чтобы итеративно тюнить на реальных документах.
