// Lists every knowledge card and whether it is ready to show to users. Run: npm run cards
import { loadCards, showableToUsers } from "../agent/engine/index.ts";

const cards = [...loadCards().values()].sort((a, b) => a.file.localeCompare(b.file));
const ready = cards.filter(showableToUsers);
const sourced = cards.filter((c) => c.status === "sourced");

console.log(`${cards.length} cards: ${sourced.length} fully sourced, ${cards.length - sourced.length} with unverified lines, ${ready.length} reviewed and ready for users.\n`);
let section = "";
for (const c of cards) {
  if (c.section !== section) {
    section = c.section;
    console.log(`\n${section.toUpperCase()}`);
  }
  const mark = showableToUsers(c) ? "READY     " : c.status === "sourced" ? "sourced   " : "unverified";
  console.log(`  ${c.id.padEnd(4)} ${mark}  ${c.title}`);
}
console.log("\nA card is ready only when it is fully sourced AND professional_review is set to done (CLAUDE.md hard rule 5).");
