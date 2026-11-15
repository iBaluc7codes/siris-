// The Decide step. Plain rules, no AI model: the same answers always give the same advice.
// Every rule points to a card in knowledge/. The model only explains the result.
import { LEVELS } from "./types.ts";
import type { Decision, Level, Note, Reason, TriageInput } from "./types.ts";
import { QUESTION_IDS } from "./questions.ts";

const rank = (l: Level) => LEVELS.indexOf(l);
const higher = (a: Level, b: Level): Level => (rank(a) >= rank(b) ? a : b);

const NEWBORN_MAX_YEARS = 28 / 365; // card F11: under 4 weeks
const CHILD_MAX_YEARS = 18; // card D02: children vs adults
const ARCUS_CHECK_UNDER = 45; // card D04 / N10

export const HEADLINES: Record<Level, string> = {
  emergency: "Get help now: go to an emergency department or call emergency services.",
  same_day: "Get your eye checked today by a doctor.",
  gp_soon: "Make an appointment with a doctor within the next few days.",
  routine: "Book a normal appointment with your doctor. This is not urgent.",
  self_care: "This can usually be looked after at home. Keep watching for the warning signs.",
};

export const SAFETY_NET =
  "If it gets worse, or if you notice reduced vision, real pain, light hurting the eye, headache or vomiting, contact a doctor the same day."; // card R01

/** Question rules: a "yes" (or "not sure", card R04) gives this level. */
const QUESTION_RULES: Record<string, { level: Level; text: string } | undefined> = {
  vision: { level: "same_day", text: "Vision has changed." },
  pain: { level: "same_day", text: "There is real pain in the eye." },
  light: { level: "same_day", text: "Light hurts the eye." },
  headache_nausea: { level: "same_day", text: "There is headache, feeling sick or vomiting." },
  contact_lens: { level: "same_day", text: "Contact lenses are worn with a red eye." },
  injury: { level: "same_day", text: "Something hit the eye or got into it." },
  injury_sharp_or_fast: { level: "emergency", text: "Something sharp or a fast fragment may have gone into the eye." },
  chemical: { level: "emergency", text: "A chemical got into the eye." },
  heavy_discharge: { level: "same_day", text: "There is a lot of thick discharge." },
  pupil_change: { level: "same_day", text: "One pupil looks different from the other." },
  shingles_rash: { level: "same_day", text: "There is a rash or blisters near the eye." },
  one_eye: undefined, // card F09: raises concern, does not change the level
};

const CARD_OF: Record<string, string> = {
  vision: "F01",
  pain: "F02",
  light: "F03",
  headache_nausea: "F04",
  contact_lens: "F05",
  injury: "F06",
  injury_sharp_or_fast: "F06",
  chemical: "F07",
  heavy_discharge: "F08",
  one_eye: "F09",
  pupil_change: "F10",
  shingles_rash: "F12",
};

export function decide(input: TriageInput): Decision {
  const reasons: Reason[] = [];
  const notes: Note[] = [];
  const firstAid: Note[] = [];
  const isYes = (id: string) => input.answers[id] === "yes" || input.answers[id] === "unsure";

  // Hard rule 3 and card R04: no advice until every question and the age are answered.
  const missing = QUESTION_IDS.filter((id) => !input.answers[id]);
  if (input.ageYears === undefined || Number.isNaN(input.ageYears)) missing.unshift("age");
  if (missing.length > 0) {
    return {
      status: "incomplete",
      level: null,
      headline: "A few questions are still unanswered. Siris gives advice only after all of them.",
      reasons: [],
      notes: [{ card: "R04", text: "Every warning-sign question has to be answered first." }],
      firstAid: [],
      safetyNet: SAFETY_NET,
      questionsChecked: [...QUESTION_IDS],
      missing,
      cards: ["R04"],
    };
  }
  const age = input.ageYears as number;

  // Questions
  for (const id of QUESTION_IDS) {
    if (!isYes(id)) continue;
    const rule = QUESTION_RULES[id];
    if (rule) reasons.push({ card: CARD_OF[id], level: rule.level, source: "question", text: rule.text });
    if (input.answers[id] === "unsure") {
      notes.push({ card: "R04", text: `You were not sure about: ${id.replace(/_/g, " ")}. Siris counts that as yes, to be safe.` });
    }
  }
  if (isYes("pain") && isYes("headache_nausea")) {
    reasons.push({ card: "F04", level: "emergency", source: "rule", text: "A painful red eye together with headache or vomiting needs help straight away." });
  }
  if (isYes("chemical")) {
    firstAid.push({ card: "F07", text: "Rinse the eye with plenty of clean water straight away, and keep rinsing on the way to help." });
  }
  if (isYes("one_eye")) {
    notes.push({ card: "F09", text: "Only one eye is affected. That makes the warning signs more important to watch." });
  }
  if (age < NEWBORN_MAX_YEARS) {
    reasons.push({ card: "F11", level: "same_day", source: "rule", text: "A baby under 4 weeks old with a red or sticky eye is checked the same day." });
  }

  // Scan (hard rule 4: it can only add reasons, never remove them)
  const scan = input.scan;
  if (scan && scan.quality === "failed") {
    notes.push({ card: "D07", text: "The photo could not be used, so only your answers were used." });
  } else if (scan) {
    if (scan.sclera === "clear") {
      reasons.push({ card: "D01", level: "gp_soon", source: "scan", text: "The white of the eye looks clearly yellow in the photo." });
      notes.push({ card: "D01", text: "If you also feel unwell, confused, feverish or have belly pain, contact a doctor today." });
    } else if (scan.sclera === "possible") {
      notes.push({ card: "D01", text: "The white of the eye may look a little yellow, but the light can cause that. Take another photo in daylight." });
    }
    if (scan.whitePupil) {
      const child = age < CHILD_MAX_YEARS;
      reasons.push({
        card: "D02",
        level: child ? "gp_soon" : "routine",
        source: "scan",
        text: child
          ? "The pupil looks white or grey in the photo. In a child this is checked within a few days at the latest."
          : "The pupil looks white or grey in the photo.",
      });
    }
    if (scan.pupilDifference) {
      notes.push({ card: "D03", text: "The pupils look a different size in the photo. Small differences are common. Watch for a drooping eyelid, double vision or headache." });
    }
    if (scan.arcus) {
      if (age < ARCUS_CHECK_UNDER) {
        reasons.push({ card: "D04", level: "routine", source: "scan", text: "A grey-white ring around the clear front of the eye at this age is a reason for a cholesterol check." });
      } else {
        notes.push({ card: "N10", text: "A grey-white ring around the clear front of the eye is a common, harmless age change." });
      }
    }
    if (scan.pterygium) {
      reasons.push({ card: "D05", level: "routine", source: "scan", text: "There is a growth on the white of the eye towards the clear front." });
    }
    if (scan.redness === "ring") {
      reasons.push({ card: "D06", level: "same_day", source: "scan", text: "The redness forms a ring close around the clear front of the eye." });
    } else if (scan.redness === "patch") {
      notes.push({ card: "D06", text: "There is a sharply bordered red patch on the white of the eye. Without an injury this is usually harmless." });
    }
  }

  let level: Level = "self_care";
  for (const r of reasons) level = higher(level, r.level);
  if (reasons.length === 0) {
    reasons.push({ card: "R03", level: "self_care", source: "rule", text: "None of the warning signs is present." });
  }

  const cards = [...new Set(["R01", ...reasons.map((r) => r.card), ...notes.map((n) => n.card), ...firstAid.map((n) => n.card)])];
  return {
    status: "complete",
    level,
    headline: HEADLINES[level],
    reasons,
    notes,
    firstAid,
    safetyNet: SAFETY_NET,
    questionsChecked: [...QUESTION_IDS],
    missing: [],
    cards,
  };
}
