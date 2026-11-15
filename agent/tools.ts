// The agent's own actions, as Claude Agent SDK custom tools.
// Each tool is a thin wrapper around the rule engine, so the model cannot change the urgency.
import { tool, createSdkMcpServer } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import {
  AGE_QUESTION,
  LEVELS,
  QUESTIONS,
  decide,
  findCare,
  loadCards,
  makeSummary,
  questionText,
  scheduleFollowUp,
  showableToUsers,
} from "./engine/index.ts";
import type { TriageInput } from "./engine/index.ts";

const cards = loadCards();

const answer = z.enum(["yes", "no", "unsure"]);
const level = z.enum(LEVELS);
const lang = z.enum(["en", "nl"]);

const scanSchema = z
  .object({
    quality: z.enum(["ok", "failed"]),
    sclera: z.enum(["none", "possible", "clear"]).optional(),
    whitePupil: z.boolean().optional(),
    pupilDifference: z.boolean().optional(),
    arcus: z.boolean().optional(),
    pterygium: z.boolean().optional(),
    redness: z.enum(["none", "diffuse", "ring", "patch"]).optional(),
  })
  .describe("Measurements from the on-device scan. Never the photo itself.");

const triageShape = {
  ageYears: z.number().min(0).max(130).describe("Age in years. Use decimals for babies, e.g. 0.05 for about 18 days."),
  answers: z.record(z.string(), answer).describe("Answer per question id from ask_red_flags."),
  scan: scanSchema.optional(),
};

function result(data: unknown) {
  return {
    content: [{ type: "text" as const, text: JSON.stringify(data, null, 2) }],
    structuredContent: data as Record<string, unknown>,
  };
}

export const askRedFlags = tool(
  "ask_red_flags",
  "Get the full list of warning-sign questions Siris must ask every time, plus the age question.",
  { lang: lang.default("en") },
  async (args) =>
    result({
      age: { card: AGE_QUESTION.card, text: args.lang === "nl" ? AGE_QUESTION.nl : AGE_QUESTION.en },
      questions: QUESTIONS.map((q) => ({ id: q.id, card: q.card, text: questionText(q, args.lang) })),
      answerOptions: ["yes", "no", "unsure"],
    }),
  { annotations: { readOnlyHint: true } },
);

export const decideUrgency = tool(
  "decide_urgency",
  "Decide how urgently the eye needs to be seen, from the answers, age and scan. The result is final; do not change it.",
  triageShape,
  async (args) => {
    const d = decide(args as TriageInput);
    const cardStatus = Object.fromEntries(
      d.cards.map((id) => [id, cards.get(id)?.status ?? "missing"]),
    );
    return result({ ...d, cardStatus });
  },
  { annotations: { readOnlyHint: true } },
);

export const lookupCard = tool(
  "lookup_card",
  "Read a knowledge card by id (for example F02 or D01) to explain a reason in more detail.",
  { id: z.string() },
  async (args) => {
    const card = cards.get(args.id);
    if (!card) return { content: [{ type: "text" as const, text: `No card with id ${args.id}. Say you do not know.` }], isError: true };
    return result({
      id: card.id,
      title: card.title,
      status: card.status,
      showToUser: showableToUsers(card),
      instruction: showableToUsers(card)
        ? "You may explain this card in plain words."
        : "Not yet reviewed. Do not quote it to the user; use only the decision text.",
      body: card.body,
    });
  },
  { annotations: { readOnlyHint: true } },
);

export const findCareTool = tool(
  "find_care",
  "Say where to go for a given urgency level and region, with a maps link.",
  { level, region: z.enum(["NL", "UAE", "OTHER"]).default("OTHER") },
  async (args) => result(findCare(args.level, args.region)),
  { annotations: { readOnlyHint: true } },
);

export const scheduleFollowUpTool = tool(
  "schedule_follow_up",
  "Plan when Siris checks back, based on the urgency level. Returns the time and the check-in message.",
  { level },
  async (args) => result(scheduleFollowUp(args.level)),
);

export const makeSummaryTool = tool(
  "make_summary",
  "Make a plain summary the person can show a doctor. It recomputes the decision from the same input.",
  { ...triageShape, lang: lang.default("en") },
  async (args) => {
    const input = args as TriageInput;
    const decision = decide(input);
    return result({ summary: makeSummary({ ageYears: args.ageYears, answers: input.answers, scan: input.scan, decision, lang: args.lang }) });
  },
  { annotations: { readOnlyHint: true } },
);

export const sirisServer = createSdkMcpServer({
  name: "siris",
  version: "0.1.0",
  tools: [askRedFlags, decideUrgency, lookupCard, findCareTool, scheduleFollowUpTool, makeSummaryTool],
});
