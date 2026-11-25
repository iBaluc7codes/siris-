"""The Decide step. Plain rules, no AI model: the same answers always give the same advice.

Every rule points to a card in knowledge/. The model only explains the result.
"""
from __future__ import annotations

from siris.engine.questions import QUESTION_IDS
from siris.engine.types import LEVELS, Decision, Note, Reason, TriageInput

NEWBORN_MAX_YEARS = 28 / 365  # card F11: under 4 weeks
CHILD_MAX_YEARS = 18  # card D02: children vs adults
ARCUS_CHECK_UNDER = 45  # cards D04 / N10

HEADLINES = {
    "emergency": "Get help now: go to an emergency department or call emergency services.",
    "same_day": "Get your eye checked today by a doctor.",
    "gp_soon": "Make an appointment with a doctor within the next few days.",
    "routine": "Book a normal appointment with your doctor. This is not urgent.",
    "self_care": "This can usually be looked after at home. Keep watching for the warning signs.",
}

SAFETY_NET = (  # card R01
    "If it gets worse, or if you notice reduced vision, real pain, light hurting the eye, "
    "headache or vomiting, contact a doctor the same day."
)

#: A "yes" (or "not sure", card R04) to this question gives this level.
QUESTION_RULES: dict[str, tuple[str, str] | None] = {
    "vision": ("same_day", "Vision has changed."),
    "pain": ("same_day", "There is real pain in the eye."),
    "light": ("same_day", "Light hurts the eye."),
    "headache_nausea": ("same_day", "There is headache, feeling sick or vomiting."),
    "contact_lens": ("same_day", "Contact lenses are worn with a red eye."),
    "injury": ("same_day", "Something hit the eye or got into it."),
    "injury_sharp_or_fast": ("emergency", "Something sharp or a fast fragment may have gone into the eye."),
    "chemical": ("emergency", "A chemical got into the eye."),
    "heavy_discharge": ("same_day", "There is a lot of thick discharge."),
    "pupil_change": ("same_day", "One pupil looks different from the other."),
    "shingles_rash": ("same_day", "There is a rash or blisters near the eye."),
    "one_eye": None,  # card F09: raises concern, does not change the level
}

CARD_OF = {
    "vision": "F01",
    "pain": "F02",
    "light": "F03",
    "headache_nausea": "F04",
    "contact_lens": "F05",
    "injury": "F06",
    "injury_sharp_or_fast": "F06",
    "chemical": "F07",
    "heavy_discharge": "F08",
    "one_eye": "F09",
    "pupil_change": "F10",
    "shingles_rash": "F12",
}

FIRST_AID_RINSE = "Rinse the eye straight away with plenty of clean tap water, and keep rinsing on the way to help. Do not wait to find a special fluid."
FIRST_AID_NO_PRESS = "Do not rub or press on the eye, and do not try to remove anything stuck in it."
FIRST_AID_NO_RINSE = "Because something sharp may also have gone into the eye, do not rinse it and do not press on it. Get emergency help now."


def _rank(level: str) -> int:
    return LEVELS.index(level)


def _higher(a: str, b: str) -> str:
    return a if _rank(a) >= _rank(b) else b


def decide(inp: TriageInput) -> Decision:
    reasons: list[Reason] = []
    notes: list[Note] = []
    first_aid: list[Note] = []

    def is_yes(qid: str) -> bool:
        return inp.answers.get(qid) in ("yes", "unsure")

    # Hard rule 3 and card R04: no advice until every question and the age are answered.
    missing = [qid for qid in QUESTION_IDS if not inp.answers.get(qid)]
    if inp.age_years is None or inp.age_years != inp.age_years:  # None or NaN
        missing.insert(0, "age")
    if missing:
        return Decision(
            status="incomplete",
            level=None,
            headline="A few questions are still unanswered. Siris gives advice only after all of them.",
            notes=[Note("R04", "Every warning-sign question has to be answered first.")],
            safety_net=SAFETY_NET,
            questions_checked=list(QUESTION_IDS),
            missing=missing,
            cards=["R04"],
        )
    age = float(inp.age_years)

    # Questions
    for qid in QUESTION_IDS:
        if not is_yes(qid):
            continue
        rule = QUESTION_RULES.get(qid)
        if rule:
            reasons.append(Reason(CARD_OF[qid], rule[0], "question", rule[1]))
        if inp.answers.get(qid) == "unsure":
            notes.append(Note("R04", f"You were not sure about: {qid.replace('_', ' ')}. Siris counts that as yes, to be safe."))
    if is_yes("pain") and is_yes("headache_nausea"):
        reasons.append(Reason("F04", "emergency", "rule", "A painful red eye together with headache or vomiting needs help straight away."))

    # First aid (cards F06 and F07). An open eye injury must not be rinsed.
    if is_yes("chemical") and is_yes("injury_sharp_or_fast"):
        first_aid.append(Note("F07", FIRST_AID_NO_RINSE))
    elif is_yes("chemical"):
        first_aid.append(Note("F07", FIRST_AID_RINSE))
    elif is_yes("injury_sharp_or_fast"):
        first_aid.append(Note("F06", FIRST_AID_NO_PRESS))

    if is_yes("one_eye"):
        notes.append(Note("F09", "Only one eye is affected. That makes the warning signs more important to watch."))
    if age < NEWBORN_MAX_YEARS:
        reasons.append(Reason("F11", "same_day", "rule", "A baby under 4 weeks old with a red or sticky eye is checked the same day."))

    # Scan (hard rule 4: it can only add reasons, never remove them)
    scan = inp.scan
    if scan is not None and scan.quality == "failed":
        notes.append(Note("D07", "The photo could not be used, so only your answers were used."))
    elif scan is not None:
        if scan.sclera == "clear":
            reasons.append(Reason("D01", "gp_soon", "scan", "The white of the eye looks clearly yellow in the photo."))
            notes.append(Note("D01", "If you also feel unwell, confused, feverish or have belly pain, contact a doctor today."))
        elif scan.sclera == "possible":
            notes.append(Note("D01", "The white of the eye may look a little yellow, but room light can cause that. Take another photo in daylight, holding a white sheet of paper next to the eye."))
        if scan.white_pupil:
            child = age < CHILD_MAX_YEARS
            reasons.append(Reason(
                "D02",
                "gp_soon" if child else "routine",
                "scan",
                "The pupil looks white or grey in the photo. In a child this is checked within a few days."
                if child else "The pupil looks white or grey in the photo.",
            ))
        if scan.pupil_difference:
            notes.append(Note("D03", "The pupils look a different size in the photo. Small differences are common. Watch for a drooping eyelid, double vision or headache."))
        if scan.arcus:
            if age < ARCUS_CHECK_UNDER:
                reasons.append(Reason("D04", "routine", "scan", "A grey-white ring around the clear front of the eye at this age is a reason for a cholesterol check."))
            else:
                notes.append(Note("N10", "A grey-white ring around the clear front of the eye is a common, harmless age change."))
        if scan.pterygium:
            reasons.append(Reason("D05", "routine", "scan", "There is a growth on the white of the eye towards the clear front."))
        if scan.redness == "ring":
            reasons.append(Reason("D06", "same_day", "scan", "The redness forms a ring close around the clear front of the eye."))
        elif scan.redness == "patch":
            notes.append(Note("D06", "There is a sharply bordered red patch on the white of the eye. Without an injury this is usually harmless."))

    level = "self_care"
    for r in reasons:
        level = _higher(level, r.level)
    if not reasons:
        reasons.append(Reason("R03", "self_care", "rule", "None of the warning signs is present."))

    cards: list[str] = []
    for cid in ["R01", *(r.card for r in reasons), *(n.card for n in notes), *(n.card for n in first_aid)]:
        if cid not in cards:
            cards.append(cid)

    return Decision(
        status="complete",
        level=level,
        headline=HEADLINES[level],
        reasons=reasons,
        notes=notes,
        first_aid=first_aid,
        safety_net=SAFETY_NET,
        questions_checked=list(QUESTION_IDS),
        missing=[],
        cards=cards,
    )
