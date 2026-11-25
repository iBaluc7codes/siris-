"""The Act and Follow-up steps: where to go, a summary for the doctor, when to check back."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import quote

from siris.engine.questions import QUESTIONS, short_text
from siris.engine.types import Decision, ScanResult

# Emergency numbers: NL/EU 112; UAE ambulance 998 (u.ae, checked 15 Nov 2026).
CARE: dict[str, dict[str, tuple[str, str]]] = {
    "NL": {
        "emergency": ("Call 112, or go to the emergency department (spoedeisende hulp) now.", "spoedeisende hulp"),
        "same_day": ("Call your GP (huisarts) today. Outside office hours, call the huisartsenpost.", "huisartsenpost"),
        "gp_soon": ("Make an appointment with your GP (huisarts) within the next few days.", "huisarts"),
        "routine": ("Book a normal appointment with your GP (huisarts).", "huisarts"),
        "self_care": ("No appointment is needed now. A pharmacist (apotheek) can advise on self-care.", "apotheek"),
    },
    "UAE": {
        "emergency": ("Call 998 for an ambulance, or go to a hospital emergency department now.", "hospital emergency department"),
        "same_day": ("Get seen today at an eye clinic or urgent care centre.", "eye clinic urgent care"),
        "gp_soon": ("Book a clinic appointment within the next few days.", "eye clinic"),
        "routine": ("Book a normal clinic appointment.", "eye clinic"),
        "self_care": ("No appointment is needed now. A pharmacist can advise on self-care.", "pharmacy"),
    },
    "OTHER": {
        "emergency": ("Call your local emergency number, or go to an emergency department now.", "emergency department"),
        "same_day": ("Contact a doctor or urgent care service today.", "urgent care"),
        "gp_soon": ("Make an appointment with a doctor within the next few days.", "doctor"),
        "routine": ("Book a normal appointment with a doctor.", "doctor"),
        "self_care": ("No appointment is needed now. A pharmacist can advise on self-care.", "pharmacy"),
    },
}


def find_care(level: str, region: str = "OTHER") -> dict[str, str]:
    text, search = CARE[region][level]
    return {
        "level": level,
        "region": region,
        "text": text,
        "maps_link": "https://www.google.com/maps/search/?api=1&query=" + quote(search + " near me"),
    }


#: Card R05: project design choice, needs professional review.
FOLLOW_UP_HOURS = {"emergency": 1, "same_day": 4, "gp_soon": 48, "routine": 24 * 14, "self_care": 48}


def schedule_follow_up(level: str, start: Optional[datetime] = None) -> dict[str, object]:
    start = start or datetime.now(timezone.utc)
    at = start + timedelta(hours=FOLLOW_UP_HOURS[level])
    until_seen = level != "self_care"
    return {
        "level": level,
        "at": at.isoformat(timespec="minutes"),
        "card": "R05",
        "message": (
            "Siris here, checking in about your eye. Have you been seen yet? If not, or if anything has changed, let's go through the questions again."
            if until_seen else
            "Siris here, checking in about your eye. Is it better? If any warning sign has appeared, let's go through the questions again."
        ),
        "repeat_until_seen": until_seen,
    }


ANSWER_LABEL = {
    "en": {"yes": "yes", "no": "no", "unsure": "not sure"},
    "nl": {"yes": "ja", "no": "nee", "unsure": "weet niet"},
}

#: Plain words for each urgency level, so the summary never shows a code like "same_day".
ADVICE_LABEL = {
    "emergency": "emergency, get help now",
    "same_day": "same day, get the eye checked today",
    "gp_soon": "see a doctor within the next few days",
    "routine": "routine appointment, not urgent",
    "self_care": "self-care at home, watching for the warning signs",
}

SCAN_LABELS = {
    "sclera": "White of the eye",
    "white_pupil": "White or grey pupil",
    "pupil_difference": "Pupils look different in size",
    "arcus": "Grey-white ring around the cornea",
    "pterygium": "Growth towards the cornea",
    "redness": "Redness pattern",
}


def make_summary(
    age_years: float,
    answers: dict[str, Optional[str]],
    decision: Decision,
    scan: Optional[ScanResult] = None,
    lang: str = "en",
    date: Optional[datetime] = None,
) -> str:
    """A plain summary the person can show a doctor. Observations only, no diagnosis (hard rule 1)."""
    date = date or datetime.now(timezone.utc)
    lines = [
        "SIRIS SUMMARY",
        "Made by Siris, an AI assistant. This is not a diagnosis.",
        f"Date: {date.strftime('%Y-%m-%d %H:%M')} UTC",
        f"Age: {round(age_years * 365)} days" if age_years < 1 else f"Age: {int(age_years)} years",
        "",
        "Warning-sign questions:",
    ]
    for q in QUESTIONS:
        a = answers.get(q.id)
        lines.append(f"- {short_text(q, lang)}: {ANSWER_LABEL[lang][a] if a else 'not answered'}")
    lines.append("")
    if scan is None:
        lines.append("Photo: none taken.")
    elif scan.quality == "failed":
        lines.append("Photo: failed the quality check, not used.")
    else:
        lines.append("Photo observations (measured on the phone):")
        for key, label in SCAN_LABELS.items():
            v = getattr(scan, key)
            if v in (None, False, "none"):
                continue
            lines.append(f"- {label}: {'seen' if v is True else v}")
    lines.append("")
    advice = ADVICE_LABEL[decision.level] if decision.level else "none yet (questions unanswered)"
    lines.append(f"Advice given: {advice}")
    for r in decision.reasons:
        lines.append(f"- {r.text} [{r.card}]")
    return "\n".join(lines)
