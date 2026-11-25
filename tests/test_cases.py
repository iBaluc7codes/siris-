"""Runs every case in eval/cases/ through the engine. Run with: pytest"""
import pytest

from siris.cases import load_cases, to_input
from siris.engine import LEVELS, QUESTION_IDS, decide

CASES = load_cases()
SCAN_CASES = [c for c in CASES if "scan" in c["input"]]


def test_at_least_20_cases():
    assert len(CASES) >= 20, f"only {len(CASES)} cases"


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['id']} {c['title']}")
def test_case(case):
    for qid in case["input"]["answers"]:
        assert qid in QUESTION_IDS, f'case uses unknown question id "{qid}"'
    d = decide(to_input(case))
    exp = case["expect"]
    assert d.status == exp["status"]
    assert d.level == exp["level"]
    for card in exp["cards"]:
        assert card in d.cards, f"expected card {card} in {d.cards}"
    if "missing" in exp:
        assert d.missing == exp["missing"]
    # Hard rule 3: every question is checked in every case
    assert d.questions_checked == list(QUESTION_IDS)


@pytest.mark.parametrize("case", SCAN_CASES, ids=lambda c: c["id"])
def test_scan_never_lowers_urgency(case):
    """Hard rule 4: a scan can raise urgency, never lower it."""
    with_scan = decide(to_input(case, with_scan=True))
    without = decide(to_input(case, with_scan=False))
    if without.level is None:
        return
    assert LEVELS.index(with_scan.level) >= LEVELS.index(without.level), f"scan lowered {without.level} to {with_scan.level}"
