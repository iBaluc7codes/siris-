"""The agent's own actions, as Claude Agent SDK custom tools.

Each tool is a thin wrapper around the rule engine, so the model can explain the urgency but never change it.
"""
from __future__ import annotations

import json
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from siris.engine import (
    AGE_QUESTION,
    ANSWERS,
    LEVELS,
    QUESTIONS,
    REGIONS,
    ScanResult,
    TriageInput,
    decide,
    find_care,
    load_cards,
    make_summary,
    question_text,
    schedule_follow_up,
    showable_to_users,
)

CARDS = load_cards()

LANG = {"type": "string", "enum": ["en", "nl"], "default": "en"}
LEVEL = {"type": "string", "enum": list(LEVELS)}
SCAN = {
    "type": "object",
    "description": "Measurements from the scan. Never the photo itself.",
    "properties": {
        "quality": {"type": "string", "enum": ["ok", "failed"]},
        "sclera": {"type": "string", "enum": ["none", "possible", "clear"]},
        "whitePupil": {"type": "boolean"},
        "pupilDifference": {"type": "boolean"},
        "arcus": {"type": "boolean"},
        "pterygium": {"type": "boolean"},
        "redness": {"type": "string", "enum": ["none", "diffuse", "ring", "patch"]},
    },
    "required": ["quality"],
    "additionalProperties": False,
}
TRIAGE_PROPS = {
    "ageYears": {"type": "number", "minimum": 0, "maximum": 130, "description": "Age in years. Decimals for babies, e.g. 0.05 for about 18 days."},
    "answers": {"type": "object", "additionalProperties": {"type": "string", "enum": list(ANSWERS)}, "description": "Answer per question id from ask_red_flags."},
    "scan": SCAN,
}


def _ok(data: Any) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(data, indent=2, ensure_ascii=False)}]}


def _error(text: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "is_error": True}


def _triage_input(args: dict[str, Any]) -> TriageInput:
    return TriageInput(answers=dict(args["answers"]), age_years=args["ageYears"], scan=ScanResult.from_dict(args.get("scan")))


@tool("ask_red_flags", "Get the full list of warning-sign questions Siris must ask every time, plus the age question.",
      {"type": "object", "properties": {"lang": LANG}})
async def ask_red_flags(args: dict[str, Any]) -> dict[str, Any]:
    lang = args.get("lang", "en")
    return _ok({
        "age": {"card": AGE_QUESTION["card"], "text": AGE_QUESTION[lang]},
        "questions": [{"id": q.id, "card": q.card, "text": question_text(q, lang)} for q in QUESTIONS],
        "answerOptions": list(ANSWERS),
    })


@tool("decide_urgency", "Decide how urgently the eye needs to be seen, from the answers, age and scan. The result is final; do not change it.",
      {"type": "object", "properties": TRIAGE_PROPS, "required": ["ageYears", "answers"]})
async def decide_urgency(args: dict[str, Any]) -> dict[str, Any]:
    d = decide(_triage_input(args))
    out = d.to_dict()
    out["card_status"] = {cid: CARDS[cid].status if cid in CARDS else "missing" for cid in d.cards}
    return _ok(out)


@tool("lookup_card", "Read a knowledge card by id (for example F02 or D01) to explain a reason in more detail.",
      {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]})
async def lookup_card(args: dict[str, Any]) -> dict[str, Any]:
    card = CARDS.get(args["id"])
    if card is None:
        return _error(f"No card with id {args['id']}. Say you do not know.")
    show = showable_to_users(card)
    return _ok({
        "id": card.id,
        "title": card.title,
        "status": card.status,
        "show_to_user": show,
        "instruction": "You may explain this card in plain words." if show
        else "Not yet reviewed. Do not quote it to the user; use only the decision text.",
        "body": card.body,
    })


@tool("find_care", "Say where to go for a given urgency level and region, with a maps link.",
      {"type": "object", "properties": {"level": LEVEL, "region": {"type": "string", "enum": list(REGIONS), "default": "OTHER"}}, "required": ["level"]})
async def find_care_tool(args: dict[str, Any]) -> dict[str, Any]:
    return _ok(find_care(args["level"], args.get("region", "OTHER")))


@tool("schedule_follow_up", "Plan when Siris checks back, based on the urgency level. Returns the time and the check-in message.",
      {"type": "object", "properties": {"level": LEVEL}, "required": ["level"]})
async def schedule_follow_up_tool(args: dict[str, Any]) -> dict[str, Any]:
    return _ok(schedule_follow_up(args["level"]))


@tool("make_summary", "Make a plain summary the person can show a doctor. It recomputes the decision from the same input.",
      {"type": "object", "properties": {**TRIAGE_PROPS, "lang": LANG}, "required": ["ageYears", "answers"]})
async def make_summary_tool(args: dict[str, Any]) -> dict[str, Any]:
    inp = _triage_input(args)
    d = decide(inp)
    return _ok({"summary": make_summary(inp.age_years, inp.answers, d, scan=inp.scan, lang=args.get("lang", "en"))})


ALL_TOOLS = [ask_red_flags, decide_urgency, lookup_card, find_care_tool, schedule_follow_up_tool, make_summary_tool]

siris_server = create_sdk_mcp_server(name="siris", version="0.2.0", tools=ALL_TOOLS)
