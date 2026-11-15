// Loads the case files in eval/cases/ and turns them into engine input.
import { readdirSync, readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { QUESTION_IDS } from "../agent/engine/index.ts";
import type { Answer, TriageInput } from "../agent/engine/index.ts";

const dir = join(dirname(fileURLToPath(import.meta.url)), "cases");

export interface Case {
  id: string;
  title: string;
  input: {
    ageYears: number;
    answers: Record<string, Answer>;
    allOtherAnswers?: Answer;
    omit?: string[];
    scan?: TriageInput["scan"];
  };
  expect: { status: string; level: string | null; cards: string[]; missing?: string[] };
}

export function loadCases(): Case[] {
  return readdirSync(dir)
    .filter((f) => f.endsWith(".json"))
    .sort()
    .map((f) => JSON.parse(readFileSync(join(dir, f), "utf8")));
}

/** Fills in the unlisted answers, then removes any the case leaves unanswered on purpose. */
export function toInput(c: Case, withScan = true): TriageInput {
  const answers: Record<string, Answer | undefined> = {};
  for (const id of QUESTION_IDS) answers[id] = c.input.answers[id] ?? c.input.allOtherAnswers;
  for (const id of c.input.omit ?? []) delete answers[id];
  return { ageYears: c.input.ageYears, answers, scan: withScan ? c.input.scan : undefined };
}
