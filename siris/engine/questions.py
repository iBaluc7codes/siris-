"""Loads the warning-sign questions from knowledge/triage/questions.json."""
from __future__ import annotations

import json

from siris import REPO_ROOT
from siris.engine.types import Question

_FILE = json.loads((REPO_ROOT / "knowledge" / "triage" / "questions.json").read_text(encoding="utf-8"))

AGE_QUESTION: dict[str, str] = _FILE["age"]
QUESTIONS: tuple[Question, ...] = tuple(Question(**q) for q in _FILE["questions"])
QUESTION_IDS: tuple[str, ...] = tuple(q.id for q in QUESTIONS)


def question_text(q: Question, lang: str = "en") -> str:
    return q.nl if lang == "nl" else q.en


def short_text(q: Question, lang: str = "en") -> str:
    return q.short_nl if lang == "nl" else q.short_en


def get_question(qid: str) -> Question:
    for q in QUESTIONS:
        if q.id == qid:
            return q
    raise KeyError(f"Unknown question id: {qid}")
