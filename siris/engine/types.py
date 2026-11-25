"""Shared types for the Siris triage engine."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Optional

#: Urgency levels, lowest to highest.
LEVELS: tuple[str, ...] = ("self_care", "routine", "gp_soon", "same_day", "emergency")
Level = Literal["self_care", "routine", "gp_soon", "same_day", "emergency"]
Answer = Literal["yes", "no", "unsure"]
Language = Literal["en", "nl"]
Region = Literal["NL", "UAE", "OTHER"]

ANSWERS: tuple[str, ...] = ("yes", "no", "unsure")
REGIONS: tuple[str, ...] = ("NL", "UAE", "OTHER")


@dataclass(frozen=True)
class Question:
    id: str
    card: str
    short_en: str
    short_nl: str
    en: str
    nl: str


@dataclass
class ScanResult:
    """What the scan reports. Measurements only, never the photo itself (CLAUDE.md hard rule 6)."""

    quality: Literal["ok", "failed"]
    sclera: Optional[Literal["none", "possible", "clear"]] = None
    white_pupil: Optional[bool] = None
    pupil_difference: Optional[bool] = None
    arcus: Optional[bool] = None
    pterygium: Optional[bool] = None
    redness: Optional[Literal["none", "diffuse", "ring", "patch"]] = None

    # Case files and tool calls use camelCase keys.
    _KEYS = {"whitePupil": "white_pupil", "pupilDifference": "pupil_difference"}

    @classmethod
    def from_dict(cls, d: Optional[dict[str, Any]]) -> Optional["ScanResult"]:
        if d is None:
            return None
        return cls(**{cls._KEYS.get(k, k): v for k, v in d.items()})

    def to_dict(self) -> dict[str, Any]:
        back = {v: k for k, v in self._KEYS.items()}
        return {back.get(k, k): v for k, v in asdict(self).items() if v is not None}


@dataclass
class TriageInput:
    answers: dict[str, Optional[str]]
    age_years: Optional[float] = None
    scan: Optional[ScanResult] = None


@dataclass
class Reason:
    """One reason behind the advice. Every reason points to a card (CLAUDE.md hard rule 2)."""

    card: str
    level: str
    source: Literal["question", "scan", "rule"]
    text: str


@dataclass
class Note:
    card: str
    text: str


@dataclass
class Decision:
    status: Literal["complete", "incomplete"]
    #: None when incomplete: no advice until every question is answered.
    level: Optional[str]
    headline: str
    reasons: list[Reason] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    first_aid: list[Note] = field(default_factory=list)
    safety_net: str = ""
    #: Every question id the engine checked. Must equal the full question list.
    questions_checked: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    #: All card ids used in this decision.
    cards: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
