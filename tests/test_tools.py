"""The agent tools give the engine's answer, unchanged. Run with: pytest"""
import asyncio
import json

import pytest

pytest.importorskip("claude_agent_sdk")

from siris.engine import QUESTION_IDS  # noqa: E402
from siris.tools import ALL_TOOLS, decide_urgency, find_care_tool, lookup_card, make_summary_tool  # noqa: E402


def call(t, args):
    result = asyncio.run(t.handler(args))
    return result, json.loads(result["content"][0]["text"]) if not result.get("is_error") else None


def all_no():
    return {qid: "no" for qid in QUESTION_IDS}


def test_tool_names_match_claude_md():
    assert {t.name for t in ALL_TOOLS} == {"ask_red_flags", "decide_urgency", "lookup_card", "find_care", "schedule_follow_up", "make_summary"}


def test_decide_tool_returns_engine_level_and_card_status():
    _, data = call(decide_urgency, {"ageYears": 30, "answers": all_no(), "scan": {"quality": "ok", "sclera": "clear"}})
    assert data["level"] == "gp_soon"
    assert data["card_status"]["D01"] in ("sourced", "unverified")


def test_unreviewed_card_is_marked_not_for_users():
    _, data = call(lookup_card, {"id": "F02"})
    assert data["show_to_user"] is False


def test_unknown_card_is_an_error():
    result, _ = call(lookup_card, {"id": "ZZ9"})
    assert result["is_error"] is True


def test_find_care_tool_uae_emergency():
    _, data = call(find_care_tool, {"level": "emergency", "region": "UAE"})
    assert "998" in data["text"]


def test_summary_tool_recomputes_the_decision():
    _, data = call(make_summary_tool, {"ageYears": 30, "answers": {**all_no(), "chemical": "yes"}})
    assert "Advice given: emergency" in data["summary"]
