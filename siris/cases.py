"""Loads the case files in eval/cases/ and turns them into engine input.

The same cases are the test set, the demo set, and later the practice cases for training mode.
"""
from __future__ import annotations

import json
from typing import Any

from siris import REPO_ROOT
from siris.engine import QUESTION_IDS, ScanResult, TriageInput

CASES_DIR = REPO_ROOT / "eval" / "cases"


def load_cases() -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(CASES_DIR.glob("*.json"))]


def get_case(case_id: str) -> dict[str, Any]:
    for c in load_cases():
        if c["id"] == case_id:
            return c
    raise KeyError(f"No case {case_id} in eval/cases/")


def to_input(case: dict[str, Any], with_scan: bool = True) -> TriageInput:
    """Fills in the unlisted answers, then removes any the case leaves unanswered on purpose."""
    inp = case["input"]
    answers = {qid: inp["answers"].get(qid, inp.get("allOtherAnswers")) for qid in QUESTION_IDS}
    for qid in inp.get("omit", []):
        answers.pop(qid, None)
    scan = ScanResult.from_dict(inp.get("scan")) if with_scan else None
    return TriageInput(answers=answers, age_years=inp.get("ageYears"), scan=scan)
