# Siris: standing rules for Claude Code

## What this project is
Siris is an AI agent for eye complaints. One loop: **Scan, Ask, Decide, Act, Follow up.**
It is being built for the Create AI Agents Championship (Dubai). Prototype, pitch deck and demo video are due in January 2027.

The owner does not code. Explain every step in plain language, work in small steps, and say what you changed and how to check it.

## Scope: one project, all modules (owner decision, 25 November 2026)
The owner chose to combine four student projects (EyeSpy, Ogler EyeScan, Eyeagnosis, RetinaMind) and his own iris idea into Siris. The step-by-step plan is `docs/BUILD-PLAN.md`; follow it in order.

User-facing in the January prototype:
- **Core loop:** Ask, Decide, Act, Follow up (`siris/engine`, `siris/tools.py`).
- **Module A, front-of-eye scan** (EyeSpy and Ogler scope): quality check, pupils, yellow sclera, redness, white pupil, arcus where reliable, pigmented spot diary (`siris/scan`).
- **Module B, retina diabetic eye check** (Eyeagnosis scope): demo on public retina photos, flag only (`siris/retina`).
- **Module C, training mode:** the same engine on practice cases (`siris/training`).

Research only, never user-facing (`research/`):
- **R1, iris and health:** preregistered study design and analysis code tested on fake data.
- **R2, retina and autism/ADHD** (RetinaMind scope): protocol and leakage-safe harness tested on fake data.

Out of scope until after January:
- Any health conclusion from iris patterns or any neurodevelopmental result shown to a user.
- Phone retina-camera hardware.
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
11. **No neurodevelopmental or iris-based health output to any user.** Autism, ADHD and iris-health code lives in `research/` and is never imported by `siris/` (a test enforces this from Step 6.2).
12. **Retina results are flags, not grades.** Siris never shows a diabetic retinopathy grade, and an unusable retina photo is never reported as normal.
13. **Datasets need a licence row first.** No dataset is downloaded or used until `docs/licences.md` has a row with its terms and permission status. Models trained on non-commercial data are marked "non-commercial, demo only".

## Repo layout
```
CLAUDE.md
SOURCES.md
knowledge/   cards, one file per card (triage, normal, scan; retina from Step 5.2)
siris/       engine, scan, tools, agent, try-out; later web, retina, training
eval/        test cases with expected urgency
tests/       all checks, and artificial eyes for the scan tests
research/    iris study and neuro study (never imported by siris/)
docs/        build plan, scan method, licences, backlog, pitch material
```

## Technology choices
- **Python 3.11 or newer** for everything: engine, agent, scan. The owner chose Python on 25 November 2026.
- Web app that opens the phone camera in the browser (not built yet). Open decision: the scan code is Python, so either the photo is processed on a server in memory and discarded, or the measurements are ported to run in the browser. Hard rule 6 must hold either way. Ask the owner before building the web app.
- MediaPipe Face Landmarker (Apache 2.0) to find the eye and iris. It does not outline the pupil; `siris/scan/pupil.py` does that with OpenCV.
- Claude Agent SDK (Python, `claude-agent-sdk`) for the agent loop, with custom tools: `ask_red_flags`, `lookup_card`, `decide_urgency`, `find_care`, `schedule_follow_up`, `make_summary`.
- The model name is a setting (`SIRIS_MODEL`), not hard-coded, so cost can be compared between models.

## Build order
1. Load cards into `knowledge/`.
2. Write 20 test cases in `eval/` before any app code.
3. Ask, Decide, Act and Follow up, working on typed input. All test cases must pass.
4. Camera, quality check, measurements.
5. Training mode.

## Commands
- `python3 -m venv .venv && . .venv/bin/activate`: create and enter the Python environment (once per terminal).
- `pip install -e ".[agent,landmarks,dev]"`: install everything.
- `python -m siris.scan.landmarks --download`: download the MediaPipe model once into `models/` (not committed).
- `pytest`: run every case in `eval/cases/`, the safety checks and the scan tests. Must pass before any change is done.
- `python -m siris.cli`: answer the questions yourself. `python -m siris.cli --case C06 --region UAE` replays a case.
- `python -m siris.scan photo.jpg --debug out.png`: measure a photo and save a picture of what was measured.
- `python -m siris.card_report`: list every card and whether it is ready for users.
- `python -m siris.agent --case C06`: run a case through Claude with the Siris tools (needs `ANTHROPIC_API_KEY`).

## How the code is split
- `siris/engine/`: the rules. Plain code, no AI. Decides urgency from answers, age and scan. Same input, same output.
- `siris/scan/`: photo quality, pupil-to-iris ratio, yellowness of the white of the eye. Only measurements leave it.
- `siris/tools.py`: the six agent tools, thin wrappers around the engine, so the model can explain the urgency but never change it.
- `siris/system_prompt.md`: the agent's instructions.
- `knowledge/triage/questions.json`: the question wording. Edit wording there, not in code.
- `tests/synthetic.py`: draws artificial eyes. Passing scan tests prove the code works, not that it is accurate on real eyes.
- The sclera thresholds in `siris/scan/sclera.py` are uncalibrated. Never present a scan result as accurate until it has been tested on consented real photos.

## Definition of done for any change
- The test cases in `eval/` still pass.
- No hard rule above is broken.
- The owner has a one-paragraph explanation of what changed.

## Ask the owner before
- Adding any paid service or anything that needs an account.
- Changing a hard rule or the scope.
- Showing any card to users that is not fully verified.
