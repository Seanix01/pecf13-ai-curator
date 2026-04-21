"""Streamlit dashboard — аналитика запросов к AI-куратору.

Запуск:
    streamlit run streamlit_app/dashboard.py

Показывает:
- общие метрики (total, cache hit rate, avg latency)
- топ-10 самых частых вопросов (по top_lesson_id)
- распределение по уровням (beginner / advanced)
- последние взаимодействия в виде таблицы
"""
from __future__ import annotations

import os
from datetime import datetime

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

def _from_secrets_or_env(key: str, default: str = "") -> str:
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key, default)


BACKEND_URL = _from_secrets_or_env("BACKEND_URL", "http://127.0.0.1:8003")
DEFAULT_TOKEN = _from_secrets_or_env("ADMIN_TOKEN", "")

st.set_page_config(page_title="AI-куратор · Dashboard", page_icon="📊", layout="wide")
st.title("📊 Аналитика запросов к AI-куратору")

# Auth
with st.sidebar:
    token = st.text_input("Admin-токен", value=DEFAULT_TOKEN, type="password")
    if st.button("Обновить", use_container_width=True):
        st.rerun()

headers = {"X-Admin-Token": token} if token else {}

# Fetch
try:
    r_stats = httpx.get(f"{BACKEND_URL}/admin/stats", headers=headers, timeout=10)
    if r_stats.status_code == 401:
        st.error("Неверный токен. Введите правильный X-Admin-Token в sidebar.")
        st.stop()
    if r_stats.status_code == 503:
        st.warning("Backend запущен без ADMIN_TOKEN. Установите переменную окружения и перезапустите.")
        st.stop()
    r_stats.raise_for_status()
    stats = r_stats.json()
    r_logs = httpx.get(f"{BACKEND_URL}/admin/logs?limit=200", headers=headers, timeout=10)
    r_logs.raise_for_status()
    logs = r_logs.json()["items"]
except httpx.HTTPError as e:
    st.error(f"Ошибка подключения к backend: {e}")
    st.stop()

db = stats["db"]
cache = stats["cache"]

# KPI row
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Всего запросов", db["total_requests"])
c2.metric("Cache hit rate", f"{db['cache_hit_rate_pct']}%")
c3.metric("Уникальных студентов", db["unique_students"])
c4.metric("Avg latency", f"{db['avg_response_time_ms']} ms")
c5.metric("Avg retrieval dist", f"{db['avg_retrieval_distance']}")

st.divider()

# Top lessons
col_left, col_right = st.columns(2)
with col_left:
    st.subheader("Топ-10 самых обсуждаемых уроков")
    if db["top_lessons"]:
        df = pd.DataFrame(db["top_lessons"])
        fig = px.bar(
            df, x="count", y="lesson_id", orientation="h",
            labels={"count": "запросов", "lesson_id": ""},
            color="count", color_continuous_scale="Blues",
        )
        fig.update_layout(height=360, margin=dict(l=40, r=20, t=20, b=40), yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Пока нет данных.")

with col_right:
    st.subheader("По уровням студентов")
    if db["by_level"]:
        df = pd.DataFrame(
            [{"level": k, "count": v} for k, v in db["by_level"].items()]
        )
        fig = px.pie(df, names="level", values="count", hole=0.4)
        fig.update_layout(height=360, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Пока нет данных.")

st.divider()

# By module
st.subheader("Запросы по трекам")
if db["by_module"]:
    df = pd.DataFrame(
        [{"module": k, "count": v} for k, v in db["by_module"].items()]
    )
    fig = px.bar(df, x="module", y="count", color="module", text="count")
    fig.update_layout(height=280, margin=dict(l=40, r=20, t=20, b=40), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Пока нет данных.")

# Log table
st.subheader("Последние взаимодействия")
if logs:
    df = pd.DataFrame(logs)
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M:%S")
    df["query"] = df["query"].str.slice(0, 80)
    df["response"] = df["response"].str.slice(0, 120)
    cols = [
        "timestamp", "student_id", "student_level", "query",
        "top_lesson_id", "top_distance", "response_time_ms", "from_cache",
    ]
    cols = [c for c in cols if c in df.columns]
    st.dataframe(df[cols], use_container_width=True, height=360)
else:
    st.info("Логов пока нет.")

st.caption(f"Обновлено: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} · Backend: {BACKEND_URL}")
