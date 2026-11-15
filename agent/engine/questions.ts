// Loads the warning-sign questions from knowledge/triage/questions.json.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import type { Language, Question } from "./types.ts";

const here = dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = join(here, "..", "..");

interface QuestionFile {
  age: { card: string; en: string; nl: string };
  questions: Question[];
}

const file: QuestionFile = JSON.parse(
  readFileSync(join(REPO_ROOT, "knowledge", "triage", "questions.json"), "utf8"),
);

export const AGE_QUESTION = file.age;
export const QUESTIONS: readonly Question[] = file.questions;
export const QUESTION_IDS: readonly string[] = QUESTIONS.map((q) => q.id);

export function questionText(q: Question, lang: Language): string {
  return lang === "nl" ? q.nl : q.en;
}

export function shortText(q: Question, lang: Language): string {
  return lang === "nl" ? q.short_nl : q.short_en;
}

export function getQuestion(id: string): Question {
  const q = QUESTIONS.find((x) => x.id === id);
  if (!q) throw new Error(`Unknown question id: ${id}`);
  return q;
}
