// Try Siris on typed input, without an AI model or API key.
//   npm run try                       answer the questions yourself
//   npm run try -- --case C06         replay a test case (also the start of training mode)
//   npm run try -- --lang nl --region NL
import { createInterface } from "node:readline/promises";
import { stdin, stdout } from "node:process";
import {
  AGE_QUESTION,
  QUESTIONS,
  decide,
  findCare,
  makeSummary,
  questionText,
  scheduleFollowUp,
} from "./engine/index.ts";
import type { Answer, Language, Region, TriageInput } from "./engine/index.ts";
import { loadCases, toInput } from "../eval/cases.ts";

function flag(name: string): string | undefined {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 ? process.argv[i + 1] : undefined;
}

const lang = (flag("lang") ?? "en") as Language;
const region = (flag("region") ?? "OTHER") as Region;
const caseId = flag("case");

const LABEL: Record<string, string> = {
  emergency: "EMERGENCY",
  same_day: "SAME DAY",
  gp_soon: "DOCTOR WITHIN A FEW DAYS",
  routine: "ROUTINE APPOINTMENT",
  self_care: "SELF-CARE",
};

async function askAll(): Promise<TriageInput> {
  const rl = createInterface({ input: stdin, output: stdout, terminal: stdin.isTTY });
  const lines = rl[Symbol.asyncIterator]();
  const ask = async (prompt: string): Promise<string> => {
    stdout.write(prompt);
    const next = await lines.next();
    if (next.done) throw new Error("Input ended before all questions were answered.");
    if (!stdin.isTTY) stdout.write(next.value + "\n");
    return next.value;
  };
  console.log("Siris (AI assistant, prototype). Answer y = yes, n = no, ? = not sure.\n");
  let age = NaN;
  while (Number.isNaN(age)) {
    const a = await ask(`${lang === "nl" ? AGE_QUESTION.nl : AGE_QUESTION.en} (years, e.g. 0.05 for a newborn) `);
    age = a.trim() === "" ? NaN : Number(a.replace(",", "."));
  }
  const answers: Record<string, Answer> = {};
  for (const q of QUESTIONS) {
    let a: Answer | undefined;
    while (!a) {
      const r = (await ask(`${questionText(q, lang)} [y/n/?] `)).trim().toLowerCase();
      a = r.startsWith("y") || r.startsWith("j") ? "yes" : r.startsWith("n") ? "no" : r.startsWith("?") ? "unsure" : undefined;
    }
    answers[q.id] = a;
  }
  rl.close();
  return { ageYears: age, answers };
}

let input: TriageInput;
if (caseId) {
  const c = loadCases().find((x) => x.id === caseId);
  if (!c) throw new Error(`No case ${caseId}`);
  console.log(`Case ${c.id}: ${c.title}\n`);
  input = toInput(c);
} else {
  input = await askAll();
}

const d = decide(input);
console.log("\n" + "=".repeat(60));
if (d.status === "incomplete") {
  console.log(d.headline);
  console.log("Still to answer: " + d.missing.join(", "));
  process.exit(0);
}
for (const f of d.firstAid) console.log(`FIRST AID: ${f.text} [${f.card}]`);
console.log(`${LABEL[d.level!]}: ${d.headline}\n`);
console.log("Why:");
for (const r of d.reasons) console.log(`  - ${r.text} [${r.card}]`);
if (d.notes.length) {
  console.log("Also:");
  for (const n of d.notes) console.log(`  - ${n.text} [${n.card}]`);
}
const care = findCare(d.level!, region);
console.log(`\nWhere to go: ${care.text}\n  ${care.mapsLink}`);
console.log(`\nSafety net: ${d.safetyNet}`);
const fu = scheduleFollowUp(d.level!);
console.log(`\nSiris will check back at ${fu.at.slice(0, 16).replace("T", " ")} UTC.`);
console.log("\n" + "-".repeat(60));
console.log(makeSummary({ ageYears: input.ageYears!, answers: input.answers, scan: input.scan, decision: d, lang }));
console.log("-".repeat(60));
console.log("Prototype: the medical content has not yet been reviewed by an eye professional.");
