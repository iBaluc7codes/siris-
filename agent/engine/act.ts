// The Act and Follow-up steps: where to go, a summary for the doctor, when to check back.
import type { Answer, Decision, Language, Level, Region, ScanResult } from "./types.ts";
import { QUESTIONS, shortText } from "./questions.ts";

// Emergency numbers: NL/EU 112; UAE ambulance 998 (u.ae, checked 15 Nov 2026).
const CARE: Record<Region, Record<Level, { text: string; search: string }>> = {
  NL: {
    emergency: { text: "Call 112, or go to the emergency department (spoedeisende hulp) now.", search: "spoedeisende hulp" },
    same_day: { text: "Call your GP (huisarts) today. Outside office hours, call the huisartsenpost.", search: "huisartsenpost" },
    gp_soon: { text: "Make an appointment with your GP (huisarts) within the next few days.", search: "huisarts" },
    routine: { text: "Book a normal appointment with your GP (huisarts).", search: "huisarts" },
    self_care: { text: "No appointment is needed now. A pharmacist (apotheek) can advise on self-care.", search: "apotheek" },
  },
  UAE: {
    emergency: { text: "Call 998 for an ambulance, or go to a hospital emergency department now.", search: "hospital emergency department" },
    same_day: { text: "Get seen today at an eye clinic or urgent care centre.", search: "eye clinic urgent care" },
    gp_soon: { text: "Book a clinic appointment within the next few days.", search: "eye clinic" },
    routine: { text: "Book a normal clinic appointment.", search: "eye clinic" },
    self_care: { text: "No appointment is needed now. A pharmacist can advise on self-care.", search: "pharmacy" },
  },
  OTHER: {
    emergency: { text: "Call your local emergency number, or go to an emergency department now.", search: "emergency department" },
    same_day: { text: "Contact a doctor or urgent care service today.", search: "urgent care" },
    gp_soon: { text: "Make an appointment with a doctor within the next few days.", search: "doctor" },
    routine: { text: "Book a normal appointment with a doctor.", search: "doctor" },
    self_care: { text: "No appointment is needed now. A pharmacist can advise on self-care.", search: "pharmacy" },
  },
};

export function findCare(level: Level, region: Region) {
  const c = CARE[region][level];
  return {
    level,
    region,
    text: c.text,
    mapsLink: `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(c.search + " near me")}`,
  };
}

// Card R05: project design choice, needs professional review.
const FOLLOW_UP_HOURS: Record<Level, number> = {
  emergency: 1,
  same_day: 4,
  gp_soon: 48,
  routine: 24 * 14,
  self_care: 48,
};

export function scheduleFollowUp(level: Level, from: Date = new Date()) {
  const at = new Date(from.getTime() + FOLLOW_UP_HOURS[level] * 3600 * 1000);
  const untilSeen = level !== "self_care";
  return {
    level,
    at: at.toISOString(),
    card: "R05",
    message: untilSeen
      ? "Siris here, checking in about your eye. Have you been seen yet? If not, or if anything has changed, let's go through the questions again."
      : "Siris here, checking in about your eye. Is it better? If any warning sign has appeared, let's go through the questions again.",
    repeatUntilSeen: untilSeen,
  };
}

const ANSWER_LABEL: Record<Language, Record<Answer, string>> = {
  en: { yes: "yes", no: "no", unsure: "not sure" },
  nl: { yes: "ja", no: "nee", unsure: "weet niet" },
};

const SCAN_LABELS: Record<string, string> = {
  sclera: "White of the eye",
  whitePupil: "White or grey pupil",
  pupilDifference: "Pupils look different in size",
  arcus: "Grey-white ring around the cornea",
  pterygium: "Growth towards the cornea",
  redness: "Redness pattern",
};

/** A plain summary the person can show a doctor. Observations only, no diagnosis (hard rule 1). */
export function makeSummary(args: {
  ageYears: number;
  answers: Record<string, Answer | undefined>;
  scan?: ScanResult;
  decision: Decision;
  lang?: Language;
  date?: Date;
}): string {
  const lang = args.lang ?? "en";
  const lines: string[] = [];
  lines.push("SIRIS SUMMARY");
  lines.push("Made by Siris, an AI assistant. This is not a diagnosis.");
  lines.push(`Date: ${(args.date ?? new Date()).toISOString().slice(0, 16).replace("T", " ")} UTC`);
  lines.push(`Age: ${args.ageYears < 1 ? `${Math.round(args.ageYears * 365)} days` : `${Math.floor(args.ageYears)} years`}`);
  lines.push("");
  lines.push("Warning-sign questions:");
  for (const q of QUESTIONS) {
    const a = args.answers[q.id];
    lines.push(`- ${shortText(q, lang)}: ${a ? ANSWER_LABEL[lang][a] : "not answered"}`);
  }
  lines.push("");
  if (!args.scan) {
    lines.push("Photo: none taken.");
  } else if (args.scan.quality === "failed") {
    lines.push("Photo: failed the quality check, not used.");
  } else {
    lines.push("Photo observations (measured on the phone):");
    for (const [key, label] of Object.entries(SCAN_LABELS)) {
      const v = (args.scan as unknown as Record<string, unknown>)[key];
      if (v === undefined || v === false || v === "none") continue;
      lines.push(`- ${label}: ${v === true ? "seen" : String(v)}`);
    }
  }
  lines.push("");
  lines.push(`Advice given: ${args.decision.level ?? "none yet (questions unanswered)"}`);
  for (const r of args.decision.reasons) lines.push(`- ${r.text} [${r.card}]`);
  return lines.join("\n");
}
