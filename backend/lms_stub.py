"""LMS API stub — читает fake-данные из course_materials/*.json.

В реальной интеграции заменяется на HTTP-запрос к настоящей LMS.
Функции используются и в /chat (куратор подсматривает расписание),
и в Streamlit-дашборде (показ дедлайнов).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent.parent / "course_materials"


def load_schedule() -> dict[str, Any]:
    with open(BASE / "schedule.json", encoding="utf-8") as f:
        return json.load(f)


def load_assignments() -> dict[str, Any]:
    with open(BASE / "assignments.json", encoding="utf-8") as f:
        return json.load(f)


def find_lesson_by_id(lesson_id: str) -> dict[str, Any] | None:
    sched = load_schedule()
    for module in sched.get("modules", []):
        for lesson in module.get("lessons", []):
            if lesson["lesson_id"].lower() == lesson_id.lower():
                return {
                    "lesson_id": lesson["lesson_id"],
                    "module": module["name"],
                    "deadline": lesson["deadline"],
                    "topic": lesson["topic"],
                }
    return None


def lessons_in_module(module_prefix: str) -> list[dict[str, Any]]:
    sched = load_schedule()
    out: list[dict[str, Any]] = []
    for module in sched.get("modules", []):
        if module["module_id"].lower() == module_prefix.lower():
            for l in module["lessons"]:
                out.append(
                    {
                        "lesson_id": l["lesson_id"],
                        "deadline": l["deadline"],
                        "topic": l["topic"],
                    }
                )
    return out


def get_assignment(lesson_id: str) -> dict[str, Any] | None:
    asn = load_assignments()
    for a in asn.get("assignments", []):
        if a["lesson_id"].lower() == lesson_id.lower():
            return a
    return None
