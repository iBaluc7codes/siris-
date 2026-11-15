// Runs every case in eval/cases/ through the engine. Run with: npm test
import { test } from "node:test";
import assert from "node:assert/strict";
import { decide, QUESTION_IDS, LEVELS } from "../agent/engine/index.ts";
import { loadCases, toInput } from "./cases.ts";

const cases = loadCases();

test("there are at least 20 cases", () => {
  assert.ok(cases.length >= 20, `only ${cases.length} cases`);
});

for (const c of cases) {
  test(`${c.id}: ${c.title}`, () => {
    for (const id of Object.keys(c.input.answers)) {
      assert.ok(QUESTION_IDS.includes(id), `case uses unknown question id "${id}"`);
    }
    const d = decide(toInput(c));
    assert.equal(d.status, c.expect.status, "status");
    assert.equal(d.level, c.expect.level, "urgency level");
    for (const card of c.expect.cards) assert.ok(d.cards.includes(card), `expected card ${card} in ${d.cards.join(", ")}`);
    if (c.expect.missing) assert.deepEqual(d.missing, c.expect.missing, "missing questions");
    // Hard rule 3: every question is checked in every case
    assert.deepEqual(d.questionsChecked, [...QUESTION_IDS], "all questions checked");
  });
}

// Hard rule 4: a scan can raise urgency, never lower it
for (const c of cases.filter((x) => x.input.scan)) {
  test(`${c.id}: scan never lowers urgency`, () => {
    const withScan = decide(toInput(c, true));
    const without = decide(toInput(c, false));
    if (without.level === null) return;
    assert.ok(
      LEVELS.indexOf(withScan.level!) >= LEVELS.indexOf(without.level),
      `scan lowered ${without.level} to ${withScan.level}`,
    );
  });
}
