# Siris

An AI agent for eye complaints: **Scan, Ask, Decide, Act, Follow up.** Built for the Create AI Agents Championship (Dubai, 2027).

Prototype. The medical content has not yet been reviewed by an eye professional and must not be used on real patients.

## Where the build stands (25 November 2026)

| Step from CLAUDE.md | Status |
|---|---|
| 1. Cards in `knowledge/` | 39 cards. 14 fully sourced (5 upgraded on 25 Nov after checking StatPearls, EyeWiki and NICE), 0 reviewed by a professional. |
| 2. Test cases in `eval/` | 26 cases. |
| 3. Ask, Decide, Act, Follow up on typed input | Done, in Python. Rule engine, six agent tools, terminal try-out. The Claude agent run is built but has not been run (needs an API key). |
| 4. Camera, quality check, measurements | Started. Photo quality, pupil-to-iris ratio and yellowness work on artificial test eyes. Not yet tried on a real photo. No web app yet. |
| 5. Training mode | Not started. `python -m siris.cli --case C06` replays cases already. |

88 checks pass: every case, every safety rule, the agent tools and the scan code.

**Next steps:** `docs/BUILD-PLAN.md` has the full plan, one step at a time, with a ready prompt for Claude Code per step.

## Try it

```
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[agent,landmarks,dev]"
pytest
python -m siris.cli
```

To measure your own photo (stays on your computer):

```
python -m siris.scan.landmarks --download
python -m siris.scan my-eye.jpg --debug out/check.png
```

## Why the urgency is decided by plain rules, not by the AI model

The model can be wrong in ways nobody can test in advance. Rules can be tested: the checks prove, for example, that a normal photo never lowers urgency, that "not sure" counts as "yes", that no advice is given while a question is unanswered, and that someone with a chemical splash and a possible sharp injury is never told to rinse. The model's job is to talk: ask the questions in plain language and explain the result.

## What the scan can and cannot do yet

- **Photo quality:** rejects blurred, dark, overexposed, closed-eye and too-small photos.
- **Pupils:** measures pupil size relative to the iris and flags a difference of about 1 mm or more. In very dark irises it says "could not measure" instead of guessing.
- **White of the eye:** measures yellowness. Without a white sheet of paper in the photo (or a flash and no-flash pair) it never says "clearly yellow", because room light alone can make a white eye look yellow. The tests demonstrate this.
- **Not built:** white pupil, arcus, pterygium, redness pattern.
- **Accuracy on real eyes: unknown.** The thresholds are starting values set on artificial eyes. The next step is the ten-person test in `docs/scan-method.md`.

## Folders

```
knowledge/   cards, one file per card; questions.json holds the question wording
siris/       engine (rules), scan (photo measurements), tools and agent, try-out
eval/        test cases
tests/       the checks, and artificial eyes for the scan tests
docs/        scan method, licences, research backlog
```

See `CLAUDE.md` for the rules every change must follow.
