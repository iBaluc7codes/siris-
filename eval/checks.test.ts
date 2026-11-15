// Safety and consistency checks that do not depend on a single case. Run with: npm test
import { test } from "node:test";
import assert from "node:assert/strict";
import { decide, findCare, scheduleFollowUp, makeSummary, loadCards, QUESTIONS, QUESTION_IDS, LEVELS, AGE_QUESTION } from "../agent/engine/index.ts";
import type { Answer, Region, ScanResult } from "../agent/engine/index.ts";
import { loadCases, toInput } from "./cases.ts";

const cards = loadCards();
const allNo = () => Object.fromEntries(QUESTION_IDS.map((id) => [id, "no" as Answer]));

test("every question points to a card that exists", () => {
  assert.ok(cards.has(AGE_QUESTION.card), `age question card ${AGE_QUESTION.card} missing`);
  for (const q of QUESTIONS) assert.ok(cards.has(q.card), `question ${q.id} points to missing card ${q.card}`);
});

test("question ids are unique", () => {
  assert.equal(new Set(QUESTION_IDS).size, QUESTION_IDS.length);
});

test("every card used in any decision exists in knowledge/", () => {
  for (const c of loadCases()) {
    for (const id of decide(toInput(c)).cards) assert.ok(cards.has(id), `case ${c.id} uses missing card ${id}`);
  }
});

test("every red-flag card has at least one question", () => {
  const asked = new Set(QUESTIONS.map((q) => q.card).concat(AGE_QUESTION.card));
  for (const card of cards.values()) {
    if (card.file.includes("/triage/") && card.id.startsWith("F")) assert.ok(asked.has(card.id), `red-flag card ${card.id} has no question`);
  }
});

test("a single 'yes' never gives self-care, except one-eye-only", () => {
  for (const id of QUESTION_IDS) {
    const d = decide({ ageYears: 30, answers: { ...allNo(), [id]: "yes" } });
    if (id === "one_eye") assert.equal(d.level, "self_care");
    else assert.notEqual(d.level, "self_care", `"yes" to ${id} gave self-care`);
  }
});

test("'not sure' is never treated more mildly than 'yes'", () => {
  for (const id of QUESTION_IDS) {
    const yes = decide({ ageYears: 30, answers: { ...allNo(), [id]: "yes" } });
    const unsure = decide({ ageYears: 30, answers: { ...allNo(), [id]: "unsure" } });
    assert.equal(unsure.level, yes.level, id);
  }
});

test("no advice while any single question is unanswered", () => {
  for (const id of QUESTION_IDS) {
    const answers: Record<string, Answer | undefined> = allNo();
    delete answers[id];
    const d = decide({ ageYears: 30, answers });
    assert.equal(d.status, "incomplete", id);
    assert.equal(d.level, null, id);
    assert.deepEqual(d.missing, [id]);
  }
  assert.equal(decide({ answers: allNo() }).status, "incomplete", "missing age");
});

test("every possible scan result, alone or with a red flag, never lowers urgency", () => {
  const options: ScanResult[] = [];
  for (const quality of ["ok", "failed"] as const)
    for (const sclera of ["none", "possible", "clear"] as const)
      for (const redness of ["none", "diffuse", "ring", "patch"] as const)
        for (const flag of [false, true])
          options.push({ quality, sclera, redness, whitePupil: flag, pupilDifference: flag, arcus: flag, pterygium: flag });
  for (const ageYears of [0.03, 5, 30, 70]) {
    for (const redFlag of [null, ...QUESTION_IDS]) {
      const answers = redFlag ? { ...allNo(), [redFlag]: "yes" as Answer } : allNo();
      const base = decide({ ageYears, answers }).level!;
      for (const scan of options) {
        const lvl = decide({ ageYears, answers, scan }).level!;
        assert.ok(LEVELS.indexOf(lvl) >= LEVELS.indexOf(base), `scan lowered ${base} to ${lvl}`);
      }
    }
  }
});

test("no decision text names a disease (hard rule 1)", () => {
  const banned = /glaucoma|uveitis|keratitis|conjunctivitis|cancer|retinoblastoma|cataract|jaundice|melanoma|infection|diagnos(is|ed) (of|with)/i;
  for (const c of loadCases()) {
    const d = decide(toInput(c));
    const text = [d.headline, d.safetyNet, ...d.reasons.map((r) => r.text), ...d.notes.map((n) => n.text), ...d.firstAid.map((n) => n.text)].join(" ");
    assert.doesNotMatch(text, banned, c.id);
  }
});

test("find care gives a text and a maps link for every level and region", () => {
  for (const region of ["NL", "UAE", "OTHER"] as Region[])
    for (const level of LEVELS) {
      const c = findCare(level, region);
      assert.ok(c.text.length > 10);
      assert.match(c.mapsLink, /^https:\/\/www\.google\.com\/maps\/search\//);
    }
  assert.match(findCare("emergency", "UAE").text, /998/);
  assert.match(findCare("emergency", "NL").text, /112/);
});

test("follow-up is sooner for more urgent advice", () => {
  const t0 = new Date("2026-11-15T12:00:00Z");
  const times = LEVELS.filter((l) => l !== "self_care").map((l) => Date.parse(scheduleFollowUp(l, t0).at));
  for (let i = 1; i < times.length; i++) assert.ok(times[i] <= times[i - 1], "more urgent level must check back sooner");
  assert.equal(scheduleFollowUp("same_day", t0).repeatUntilSeen, true);
});

test("summary says it is from an AI and not a diagnosis, and lists every question", () => {
  const answers = allNo();
  const d = decide({ ageYears: 30, answers });
  const s = makeSummary({ ageYears: 30, answers, decision: d });
  assert.match(s, /AI assistant/);
  assert.match(s, /not a diagnosis/);
  for (const q of QUESTIONS) assert.ok(s.includes(q.short_en), q.id);
});
