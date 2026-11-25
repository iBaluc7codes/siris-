"""Runs one case through Claude with the Siris tools, and prints Claude's answer.

Usage:
    python -m siris.agent --case C06 [--lang en|nl] [--region NL|UAE|OTHER]

Needs ANTHROPIC_API_KEY in the environment. The model is set with SIRIS_MODEL.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from siris import PACKAGE_DIR
from siris.cases import get_case, to_input


async def run(case_id: str, lang: str, region: str) -> int:
    from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, ToolUseBlock, query

    from siris.tools import siris_server

    case = get_case(case_id)
    inp = to_input(case)
    prompt = "\n".join([
        f'A person reports an eye problem: "{case["title"]}".',
        f"Language: {lang}. Region: {region}.",
        f"Age in years: {inp.age_years}.",
        f"Their answers to the warning-sign questions: {json.dumps(inp.answers)}.",
        f"Measurements from the scan: {json.dumps(inp.scan.to_dict())}." if inp.scan else "No photo was taken.",
        "Use your tools and give them your answer.",
    ])
    options = ClaudeAgentOptions(
        model=os.environ.get("SIRIS_MODEL", "claude-sonnet-5-5"),
        system_prompt=(PACKAGE_DIR / "system_prompt.md").read_text(encoding="utf-8"),
        tools=[],  # no built-in tools: Siris can only use its own tools
        mcp_servers={"siris": siris_server},
        allowed_tools=["mcp__siris__*"],
        max_turns=12,
    )
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"[tool] {block.name}", file=sys.stderr)
        elif isinstance(message, ResultMessage):
            if message.is_error:
                print(f"Run ended: {message.subtype}", file=sys.stderr)
                return 1
            print(message.result)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Run one Siris case through Claude.")
    p.add_argument("--case", default="C01")
    p.add_argument("--lang", default="en", choices=["en", "nl"])
    p.add_argument("--region", default="OTHER", choices=["NL", "UAE", "OTHER"])
    a = p.parse_args()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set. Copy .env.example to .env, add your key, then run:", file=sys.stderr)
        print("  set -a; . ./.env; set +a; python -m siris.agent --case C06", file=sys.stderr)
        return 1
    return asyncio.run(run(a.case, a.lang, a.region))


if __name__ == "__main__":
    sys.exit(main())
