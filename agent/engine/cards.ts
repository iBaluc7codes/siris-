// Reads the knowledge cards in knowledge/*/ so every statement can show its card and status.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { REPO_ROOT } from "./questions.ts";

export interface Card {
  id: string;
  title: string;
  section: string;
  status: "sourced" | "unverified";
  professionalReview: string;
  file: string;
  body: string;
}

function field(frontmatter: string, name: string): string {
  const m = frontmatter.match(new RegExp(`^${name}:\\s*"?(.*?)"?\\s*$`, "m"));
  return m ? m[1] : "";
}

export function loadCards(): Map<string, Card> {
  const cards = new Map<string, Card>();
  const base = join(REPO_ROOT, "knowledge");
  for (const section of readdirSync(base, { withFileTypes: true })) {
    if (!section.isDirectory()) continue;
    for (const name of readdirSync(join(base, section.name))) {
      if (!name.endsWith(".md")) continue;
      const text = readFileSync(join(base, section.name, name), "utf8");
      const parts = text.split(/^---\s*$/m);
      if (parts.length < 3) continue;
      const fm = parts[1];
      const id = field(fm, "id");
      cards.set(id, {
        id,
        title: field(fm, "title"),
        section: field(fm, "section"),
        status: field(fm, "status") === "sourced" ? "sourced" : "unverified",
        professionalReview: field(fm, "professional_review"),
        file: `knowledge/${section.name}/${name}`,
        body: parts.slice(2).join("---").trim(),
      });
    }
  }
  return cards;
}

/** A card may be shown to users only when sourced AND reviewed (CLAUDE.md hard rule 5). */
export function showableToUsers(card: Card): boolean {
  return card.status === "sourced" && card.professionalReview === "done";
}
