# Siris: standing rules for Claude Code

## What this project is
Siris is an AI agent for eye complaints. One loop: **Scan, Ask, Decide, Act, Follow up.**
It is being built for the Create AI Agents Championship (Dubai). Prototype, pitch deck and demo video are due in January 2027.

The owner does not code. Explain every step in plain language, work in small steps, and say what you changed and how to check it.

## Scope for the January prototype
In scope:
- **Scan:** guided eye photo in a web app, quality check, five visible signs (redness, yellow sclera, white pupil or cataract, pterygium, arcus), pupil size where reliable.
- **Ask:** the red-flag questions in `knowledge/triage/`.
- **Decide:** urgency level plus a plain explanation.
- **Act:** find care nearby, create a reminder or calendar entry, produce a summary the person can show a doctor.
- **Follow up:** check back until the person has been seen.
- **Training mode:** the same engine running on practice cases from `eval/`.

Out of scope until after January:
- Any health conclusion from iris patterns.
- Retina imaging.
- Real clinic booking systems.
- A native mobile app.

## Hard rules (never break these)
1. **No diagnosis.** Siris says what is visible and how urgent it is to be seen. It never tells a person they have a disease.
2. **Every medical statement comes from a card** in `knowledge/` and shows its source. If no card covers it, Siris says it does not know.
3. **All red-flag questions are asked every time.** A mild-looking photo never skips a question.
4. **A scan can raise urgency, never lower it.** A red flag from the questions always wins.
5. **Unverified cards are not shown to users.** Lines tagged [T] must be checked at the source or reviewed by an eye professional first.
6. **Eye photos stay on the device** by default. Send measurements and answers to the model, not the image. Never store or commit photos of real people.
7. **No secrets in the repo.** API keys go in environment variables. `.env` is in `.gitignore`.
8. **Original work only.** Do not copy code from other eye-scanner projects. Open-source libraries are fine when the licence allows commercial use; record each one in `docs/licences.md`.
9. **Follow `SOURCES.md` use rules.** Only LOAD sources may be committed.
10. **Tell the user they are talking to an AI.**

## Repo layout
```
CLAUDE.md
SOURCES.md
knowledge/   finding cards, one file per card
agent/       agent instructions and custom tools
app/         web app (camera, questions, results)
eval/        test cases with expected urgency and expected questions
docs/        research reports, licences, backlog, pitch material
```

## Technology choices
- Web app that opens the phone camera in the browser.
- MediaPipe Face Landmarker (Apache 2.0) on the device to find the eye and iris. It does not outline the pupil; that needs a separate step.
- Claude Agent SDK for the agent loop, with custom tools: `ask_red_flags`, `lookup_card`, `decide_urgency`, `find_care`, `schedule_follow_up`, `make_summary`.
- The model name is a setting, not hard-coded, so cost can be compared between models.

## Build order
1. Load cards into `knowledge/`.
2. Write 20 test cases in `eval/` before any app code.
3. Ask, Decide, Act and Follow up, working on typed input. All test cases must pass.
4. Camera, quality check, measurements.
5. Training mode.

## Commands
- `npm install`: install dependencies (Node 22.18 or newer).
- `npm test`: run every case in `eval/cases/` plus the safety checks. Must pass before any change is done.
- `npx tsc -p .`: type check.
- `npm run try`: answer the questions yourself in the terminal. `npm run try -- --case C06 --region UAE` replays a case.
- `npm run cards`: list every card and whether it is ready for users.
- `node --env-file=.env agent/agent.ts --case C06`: run a case through Claude with the Siris tools (needs `ANTHROPIC_API_KEY`).

## How the code is split
- `agent/engine/`: the rules. Plain code, no AI. Decides urgency from answers, age and scan. Same input, same output.
- `agent/tools.ts`: the six agent tools, thin wrappers around the engine, so the model can explain the urgency but never change it.
- `agent/system-prompt.md`: the agent's instructions.
- `knowledge/triage/questions.json`: the question wording. Edit wording there, not in code.

## Definition of done for any change
- The test cases in `eval/` still pass.
- No hard rule above is broken.
- The owner has a one-paragraph explanation of what changed.

## Ask the owner before
- Adding any paid service or anything that needs an account.
- Changing a hard rule or the scope.
- Showing any card to users that is not fully verified.
