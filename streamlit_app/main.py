"""Streamlit UI: главный экран AI-куратора курса Zerocoder.

Запуск:
    streamlit run streamlit_app/main.py

Подключается к backend через BACKEND_URL (default http://127.0.0.1:8003).
"""
from __future__ import annotations

import os
import uuid

import httpx
import streamlit as st

def _backend_url() -> str:
    try:
        return st.secrets["BACKEND_URL"]
    except Exception:
        return os.getenv("BACKEND_URL", "http://127.0.0.1:8003")


BACKEND_URL = _backend_url()

st.set_page_config(
    page_title="AI-куратор Zerocoder",
    page_icon="🎓",
    layout="centered",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 2rem; max-width: 820px; }
      .chat-row { padding: 12px 16px; border-radius: 12px; margin-bottom: 8px;
                  font-size: 15px; line-height: 1.5; }
      .chat-row.user { background: #1e3a5f; color: #e6e9ef; }
      .chat-row.bot  { background: #1a1f2b; color: #e6e9ef; border: 1px solid #2a3142; }
      .src { font-size: 12px; color: #8b94a8; margin-top: 6px; }
      .meta { font-size: 11px; color: #666; margin-top: 4px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🎓 AI-куратор курса Zerocoder")
st.caption(
    "Промпт-инжиниринг 3.0 · 21 урок · 3 трека (PEd / PEl / PEcf). "
    "Спроси про любой урок, тему, сложность или план изучения."
)

# Sidebar — настройки
with st.sidebar:
    st.header("Настройки")
    student_level = st.radio(
        "Ваш уровень",
        ["beginner", "advanced"],
        index=0,
        help="Влияет на стиль ответа. Beginner — с вводными и аналогиями. Advanced — сразу к сути.",
    )
    module_filter = st.selectbox(
        "Фильтр по треку (опционально)",
        ["— не фильтровать —", "PEd", "PEl", "PEcf"],
        help="Ограничить поиск материалов одним треком курса.",
    )
    module_filter = None if module_filter.startswith("—") else module_filter

    st.divider()
    if st.button("Очистить диалог", use_container_width=True):
        st.session_state.clear()
        st.rerun()

    st.divider()
    st.subheader("Примеры вопросов")
    for example in [
        "С чего начать курс?",
        "Где про fine-tuning?",
        "Чем отличаются PEl04 и PEl05?",
        "Можешь перенести дедлайн?",
        "Поставь мне зачёт",
        "Как сделать бота с памятью?",
    ]:
        if st.button(example, use_container_width=True, key=f"ex-{example}"):
            st.session_state["pending_input"] = example

# Session state
if "history" not in st.session_state:
    st.session_state.history = []
if "student_id" not in st.session_state:
    st.session_state.student_id = f"st-{uuid.uuid4().hex[:6]}"

st.caption(f"Сессия: `{st.session_state.student_id}` · Уровень: `{student_level}`")

# Render history
for turn in st.session_state.history:
    role = turn["role"]
    cls = "user" if role == "user" else "bot"
    label = "Вы" if role == "user" else "Куратор"
    content = turn["content"].replace("\n", "<br>")
    block = f'<div class="chat-row {cls}"><strong>{label}:</strong><br>{content}'
    if role == "assistant" and turn.get("sources"):
        srcs = " · ".join(f"<code>{s}</code>" for s in turn["sources"])
        block += f'<div class="src">Источники: {srcs}</div>'
    if role == "assistant" and turn.get("meta"):
        block += f'<div class="meta">{turn["meta"]}</div>'
    block += "</div>"
    st.markdown(block, unsafe_allow_html=True)

# Input — поддержка pending_input от кнопок в sidebar
default_input = st.session_state.pop("pending_input", "")
user_input = st.chat_input("Задайте вопрос куратору…") if not default_input else default_input

if user_input:
    st.session_state.history.append({"role": "user", "content": user_input})

    # Собираем короткую историю (только 6 последних реплик) для backend
    history_for_backend = [
        {"role": t["role"], "content": t["content"]}
        for t in st.session_state.history[:-1][-6:]
    ]

    payload = {
        "message": user_input,
        "student_level": student_level,
        "module_filter": module_filter,
        "history": history_for_backend,
        "student_id": st.session_state.student_id,
        "top_k": 4,
    }

    with st.spinner("Куратор ищет в материалах…"):
        try:
            r = httpx.post(f"{BACKEND_URL}/ask", json=payload, timeout=30)
            r.raise_for_status()
            data = r.json()
            st.session_state.history.append(
                {
                    "role": "assistant",
                    "content": data["answer"],
                    "sources": [
                        f"{s['lesson_id']} ({s['module']})"
                        for s in data["sources"]
                    ][:3],
                    "meta": (
                        f"{'cache' if data['from_cache'] else 'fresh'} · "
                        f"{data['latency_ms']} ms · rid={data['request_id']}"
                    ),
                }
            )
        except Exception as e:
            st.session_state.history.append(
                {
                    "role": "assistant",
                    "content": f"Ошибка связи с куратором: {e}",
                    "meta": "error",
                }
            )
    st.rerun()
