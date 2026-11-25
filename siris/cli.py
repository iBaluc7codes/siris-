"""Try Siris on typed input, without an AI model or API key.

    python -m siris.cli                         answer the questions yourself
    python -m siris.cli --case C06              replay a test case (the start of training mode)
    python -m siris.cli --lang nl --region NL
"""
from __future__ import annotations

import argparse
import sys

from siris.cases import get_case, to_input
from siris.engine import (
    AGE_QUESTION,
    QUESTIONS,
    TriageInput,
    decide,
    find_care,
    make_summary,
    question_text,
    schedule_follow_up,
)

LABEL = {
    "emergency": "EMERGENCY",
    "same_day": "SAME DAY",
    "gp_soon": "DOCTOR WITHIN A FEW DAYS",
    "routine": "ROUTINE APPOINTMENT",
    "self_care": "SELF-CARE",
}


def _ask(prompt: str) -> str:
    print(prompt, end="", flush=True)
    line = sys.stdin.readline()
    if not line:
        raise SystemExit("\nInput ended before all questions were answered.")
    if not sys.stdin.isatty():
        print(line.rstrip())
    return line.strip()


def ask_all(lang: str) -> TriageInput:
    print("Siris (AI assistant, prototype). Answer y = yes, n = no, ? = not sure.\n")
    age = None
    while age is None:
        raw = _ask(f"{AGE_QUESTION[lang]} (years, e.g. 0.05 for a newborn) ").replace(",", ".")
        try:
            age = float(raw)
        except ValueError:
            age = None
    answers: dict[str, str] = {}
    for q in QUESTIONS:
        a = None
        while a is None:
            r = _ask(f"{question_text(q, lang)} [y/n/?] ").lower()
            a = "yes" if r[:1] in ("y", "j") else "no" if r[:1] == "n" else "unsure" if r[:1] == "?" else None
        answers[q.id] = a
    return TriageInput(answers=answers, age_years=age)


def show(inp: TriageInput, lang: str, region: str) -> None:
    d = decide(inp)
    print("\n" + "=" * 60)
    if d.status == "incomplete":
        print(d.headline)
        print("Still to answer: " + ", ".join(d.missing))
        return
    for f in d.first_aid:
        print(f"FIRST AID: {f.text} [{f.card}]")
    print(f"{LABEL[d.level]}: {d.headline}\n")
    print("Why:")
    for r in d.reasons:
        print(f"  - {r.text} [{r.card}]")
    if d.notes:
        print("Also:")
        for n in d.notes:
            print(f"  - {n.text} [{n.card}]")
    care = find_care(d.level, region)
    print(f"\nWhere to go: {care['text']}\n  {care['maps_link']}")
    print(f"\nSafety net: {d.safety_net}")
    print(f"\nSiris will check back at {schedule_follow_up(d.level)['at']}.")
    print("\n" + "-" * 60)
    print(make_summary(inp.age_years, inp.answers, d, scan=inp.scan, lang=lang))
    print("-" * 60)
    print("Prototype: the medical content has not yet been reviewed by an eye professional.")


def main() -> int:
    p = argparse.ArgumentParser(description="Try Siris on typed input.")
    p.add_argument("--case", help="replay a case from eval/cases, e.g. C06")
    p.add_argument("--lang", default="en", choices=["en", "nl"])
    p.add_argument("--region", default="OTHER", choices=["NL", "UAE", "OTHER"])
    a = p.parse_args()
    if a.case:
        case = get_case(a.case)
        print(f"Case {case['id']}: {case['title']}")
        inp = to_input(case)
    else:
        inp = ask_all(a.lang)
    show(inp, a.lang, a.region)
    return 0


if __name__ == "__main__":
    sys.exit(main())
