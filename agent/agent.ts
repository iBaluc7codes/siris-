// Runs one case through Claude with the Siris tools, and prints Claude's answer.
// Usage: node agent/agent.ts --case C06 [--lang en|nl] [--region NL|UAE|OTHER]
// Needs ANTHROPIC_API_KEY in the environment. The model is set with SIRIS_MODEL.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { query } from "@anthropic-ai/claude-agent-sdk";
import { sirisServer } from "./tools.ts";
import { REPO_ROOT } from "./engine/questions.ts";
import { loadCases, toInput } from "../eval/cases.ts";

function flag(name: string, fallback: string): string {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

const caseId = flag("case", "C01");
const lang = flag("lang", "en");
const region = flag("region", "OTHER");
const model = process.env.SIRIS_MODEL ?? "claude-sonnet-5-5";

if (!process.env.ANTHROPIC_API_KEY) {
  console.error("ANTHROPIC_API_KEY is not set. Copy .env.example to .env, add your key, then run:");
  console.error("  node --env-file=.env agent/agent.ts --case C06");
  process.exit(1);
}

const c = loadCases().find((x) => x.id === caseId);
if (!c) {
  console.error(`No case ${caseId} in eval/cases/.`);
  process.exit(1);
}
const input = toInput(c);

const prompt = [
  `A person reports an eye problem: "${c.title}".`,
  `Language: ${lang}. Region: ${region}.`,
  `Age in years: ${input.ageYears}.`,
  `Their answers to the warning-sign questions: ${JSON.stringify(input.answers)}.`,
  input.scan ? `Measurements from the on-device scan: ${JSON.stringify(input.scan)}.` : "No photo was taken.",
  "Use your tools and give them your answer.",
].join("\n");

const systemPrompt = readFileSync(join(REPO_ROOT, "agent", "system-prompt.md"), "utf8");

for await (const message of query({
  prompt,
  options: {
    model,
    systemPrompt,
    tools: [], // no built-in tools: Siris can only use its own tools
    mcpServers: { siris: sirisServer },
    allowedTools: ["mcp__siris__*"],
    maxTurns: 12,
  },
})) {
  if (message.type === "assistant") {
    for (const block of message.message.content) {
      if (block.type === "tool_use") console.error(`[tool] ${block.name}`);
    }
  } else if (message.type === "result") {
    if (message.subtype === "success") console.log(message.result);
    else console.error(`Run ended: ${message.subtype}`);
  }
}
