// Shared types for the Siris triage engine.

/** Urgency levels, lowest to highest. */
export const LEVELS = ["self_care", "routine", "gp_soon", "same_day", "emergency"] as const;
export type Level = (typeof LEVELS)[number];

export type Answer = "yes" | "no" | "unsure";

export type Language = "en" | "nl";

export type Region = "NL" | "UAE" | "OTHER";

export interface Question {
  id: string;
  card: string;
  short_en: string;
  short_nl: string;
  en: string;
  nl: string;
}

/** What the on-device scan reports. Measurements only, never the photo itself. */
export interface ScanResult {
  quality: "ok" | "failed";
  sclera?: "none" | "possible" | "clear";
  whitePupil?: boolean;
  pupilDifference?: boolean;
  arcus?: boolean;
  pterygium?: boolean;
  redness?: "none" | "diffuse" | "ring" | "patch";
}

export interface TriageInput {
  ageYears?: number;
  answers: Record<string, Answer | undefined>;
  scan?: ScanResult;
}

/** One reason behind the advice. Every reason points to a card (CLAUDE.md hard rule 2). */
export interface Reason {
  card: string;
  level: Level;
  source: "question" | "scan" | "rule";
  text: string;
}

export interface Note {
  card: string;
  text: string;
}

export interface Decision {
  status: "complete" | "incomplete";
  /** null when incomplete: no advice until every question is answered. */
  level: Level | null;
  headline: string;
  reasons: Reason[];
  notes: Note[];
  firstAid: Note[];
  safetyNet: string;
  /** Every question id the engine checked. Must equal the full question list. */
  questionsChecked: string[];
  missing: string[];
  /** All card ids used in this decision. */
  cards: string[];
}
