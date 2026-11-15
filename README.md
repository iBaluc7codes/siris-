# Siris

An AI agent for eye complaints: **Scan, Ask, Decide, Act, Follow up.** Built for the Create AI Agents Championship (Dubai, 2027).

Prototype. The medical content has not yet been reviewed by an eye professional and must not be used on real patients.

## Where the build stands (15 November 2026)

| Step from CLAUDE.md | Status |
|---|---|
| 1. Cards in `knowledge/` | Done: 39 cards (18 triage rules and red flags, 14 normal variation, 7 scan signs). 9 fully sourced, 0 reviewed. |
| 2. Test cases in `eval/` | Done: 25 cases plus 12 safety checks. All 46 pass. |
| 3. Ask, Decide, Act, Follow up on typed input | Done: rule engine, six agent tools, terminal try-out. The Claude agent run is type-checked but has not been run (needs an API key). |
| 4. Camera, quality check, measurements | Not started. Method in `docs/scan-method.md`. |
| 5. Training mode | Not started. `npm run try -- --case C06` replays cases already. |

## Try it

```
npm install
npm test
npm run try
```

## Why the urgency is decided by plain rules, not by the AI model

The model can be wrong in ways nobody can test in advance. Rules can be tested: the 46 checks prove, for example, that a normal photo never lowers urgency, that "not sure" counts as "yes", and that no advice is given while a question is unanswered. The model's job is to talk: ask the questions in plain language and explain the result.

## Folders

```
knowledge/   cards, one file per card; questions.json holds the question wording
agent/       engine (rules), tools (for the AI agent), system prompt, try-out
eval/        test cases and safety checks
docs/        scan method, licences, research backlog
```

See `CLAUDE.md` for the rules every change must follow.
