"""Split the master Obsidian note into per-lesson markdown files.

Each lesson is detected by '### PE...' heading.
Output: course_materials/lectures/<lesson-id>.md with YAML frontmatter
(module, lesson_id, title, level).
"""
from __future__ import annotations

import re
from pathlib import Path

MASTER = Path(
    "/Users/daulet/Library/Mobile Documents/iCloud~md~obsidian/Documents/"
    "Obsidian Vault/🎯 AI Engineering/Prompt Engineering Курс — что изучено и зачем.md"
)
OUT = Path(__file__).resolve().parent.parent / "course_materials" / "lectures"
OUT.mkdir(parents=True, exist_ok=True)

# Map lesson-id prefix → module label + typical level
MODULE_MAP = {
    "PEd01": ("PEd — основы промптов", "beginner"),
    "PEd02": ("PEd — основы промптов", "beginner"),
    "PEd03": ("PEd — качество и процесс", "beginner"),
    "PEd04": ("PEd — качество и процесс", "intermediate"),
    "PEd05": ("PEd — качество и процесс", "intermediate"),
    "PEd06": ("PEd — инфраструктура", "intermediate"),
    "PEd07": ("PEd — инфраструктура", "advanced"),
    "PEd08": ("PEd — инфраструктура", "advanced"),
    "PEd09": ("PEd — инфраструктура", "advanced"),
    "PEl01": ("PEl — LangChain экосистема", "intermediate"),
    "PEl02": ("PEl — LangChain экосистема", "intermediate"),
    "PEl03": ("PEl — LangChain экосистема", "intermediate"),
    "PEl04": ("PEl — LangChain экосистема", "intermediate"),
    "PEl05": ("PEl — LangChain экосистема", "intermediate"),
    "PEl06": ("PEl — LangChain экосистема", "advanced"),
    "PEcf07": ("PEcf — фриланс-практика", "beginner"),
    "PEcf08": ("PEcf — фриланс-практика", "beginner"),
    "PEcf09": ("PEcf — фриланс-практика", "advanced"),
    "PEcf10": ("PEcf — фриланс-практика", "advanced"),
    "PEcf11": ("PEcf — фриланс-практика", "advanced"),
    "PEcf13": ("PEcf — фриланс-практика", "advanced"),
}


def main() -> None:
    text = MASTER.read_text(encoding="utf-8")
    # find all lesson headings
    pattern = re.compile(r"^### (PE[a-z]*\d+)\. (.+?)$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    print(f"Found {len(matches)} lesson headings")

    for i, m in enumerate(matches):
        lesson_id = m.group(1)
        title = m.group(2).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else None
        body = text[start:end].strip()
        # drop the 'type: freeform' horizontal rules + trim leading/trailing '---'
        body = re.sub(r"^---\s*$", "", body, flags=re.MULTILINE).strip()

        module, level = MODULE_MAP.get(lesson_id, ("other", "intermediate"))

        frontmatter = (
            "---\n"
            f"lesson_id: {lesson_id}\n"
            f'title: "{title}"\n'
            f'module: "{module}"\n'
            f"level: {level}\n"
            f"source: obsidian/Prompt Engineering Курс\n"
            "type: lecture\n"
            "---\n\n"
        )
        out_path = OUT / f"{lesson_id}.md"
        out_path.write_text(frontmatter + f"# {lesson_id}. {title}\n\n{body}\n", encoding="utf-8")
        print(f"  wrote {out_path.name}  ({len(body)} chars, level={level})")


if __name__ == "__main__":
    main()
