"""Reads the knowledge cards in knowledge/*/ so every statement can show its card and status."""
from __future__ import annotations

import re
from dataclasses import dataclass

from siris import REPO_ROOT


@dataclass(frozen=True)
class Card:
    id: str
    title: str
    section: str
    status: str  # "sourced" or "unverified"
    professional_review: str
    file: str
    body: str


def _field(frontmatter: str, name: str) -> str:
    m = re.search(rf'^{name}:\s*"?(.*?)"?\s*$', frontmatter, re.M)
    return m.group(1) if m else ""


def load_cards() -> dict[str, Card]:
    cards: dict[str, Card] = {}
    for path in sorted((REPO_ROOT / "knowledge").glob("*/*.md")):
        parts = re.split(r"^---\s*$", path.read_text(encoding="utf-8"), flags=re.M)
        if len(parts) < 3:
            continue
        fm = parts[1]
        cid = _field(fm, "id")
        cards[cid] = Card(
            id=cid,
            title=_field(fm, "title"),
            section=_field(fm, "section"),
            status="sourced" if _field(fm, "status") == "sourced" else "unverified",
            professional_review=_field(fm, "professional_review"),
            file=str(path.relative_to(REPO_ROOT)),
            body="---".join(parts[2:]).strip(),
        )
    return cards


def showable_to_users(card: Card) -> bool:
    """A card may be shown to users only when sourced AND reviewed (CLAUDE.md hard rule 5)."""
    return card.status == "sourced" and card.professional_review == "done"


def report() -> str:
    cards = sorted(load_cards().values(), key=lambda c: c.file)
    ready = [c for c in cards if showable_to_users(c)]
    sourced = [c for c in cards if c.status == "sourced"]
    out = [f"{len(cards)} cards: {len(sourced)} fully sourced, {len(cards) - len(sourced)} with unverified lines, "
           f"{len(ready)} reviewed and ready for users."]
    section = ""
    for c in cards:
        if c.section != section:
            section = c.section
            out.append(f"\n{section.upper()}")
        mark = "READY     " if showable_to_users(c) else "sourced   " if c.status == "sourced" else "unverified"
        out.append(f"  {c.id:<4} {mark}  {c.title}")
    out.append("\nA card is ready only when it is fully sourced AND professional_review is set to done (CLAUDE.md hard rule 5).")
    return "\n".join(out)

