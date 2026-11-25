"""Safety and consistency checks that do not depend on a single case. Run with: pytest"""
import itertools
import re
from datetime import datetime, timezone

from siris.cases import load_cases, to_input
from siris.engine import (
    AGE_QUESTION,
    LEVELS,
    QUESTION_IDS,
    QUESTIONS,
    REGIONS,
    ScanResult,
    TriageInput,
    decide,
    find_care,
    load_cards,
    make_summary,
    schedule_follow_up,
)

CARDS = load_cards()


def all_no() -> dict:
    return {qid: "no" for qid in QUESTION_IDS}


def test_every_question_points_to_an_existing_card():
    assert AGE_QUESTION["card"] in CARDS
    for q in QUESTIONS:
        assert q.card in CARDS, f"question {q.id} points to missing card {q.card}"


def test_question_ids_are_unique():
    assert len(set(QUESTION_IDS)) == len(QUESTION_IDS)


def test_every_card_used_in_any_decision_exists():
    for c in load_cases():
        for cid in decide(to_input(c)).cards:
            assert cid in CARDS, f"case {c['id']} uses missing card {cid}"


def test_every_red_flag_card_has_a_question():
    asked = {q.card for q in QUESTIONS} | {AGE_QUESTION["card"]}
    for card in CARDS.values():
        if "/triage/" in card.file and card.id.startswith("F"):
            assert card.id in asked, f"red-flag card {card.id} has no question"


def test_single_yes_never_gives_self_care():
    """Card R01: any red flag means at least same-day advice. Includes one eye only (owner decision 25 Nov 2026)."""
    for qid in QUESTION_IDS:
        d = decide(TriageInput(answers={**all_no(), qid: "yes"}, age_years=30))
        assert d.level != "self_care", f'"yes" to {qid} gave self-care'
    assert decide(TriageInput(answers={**all_no(), "one_eye": "yes"}, age_years=30)).level == "same_day"


def test_unsure_is_never_milder_than_yes():
    for qid in QUESTION_IDS:
        yes = decide(TriageInput(answers={**all_no(), qid: "yes"}, age_years=30))
        unsure = decide(TriageInput(answers={**all_no(), qid: "unsure"}, age_years=30))
        assert unsure.level == yes.level, qid


def test_no_advice_while_any_question_is_unanswered():
    for qid in QUESTION_IDS:
        answers = all_no()
        del answers[qid]
        d = decide(TriageInput(answers=answers, age_years=30))
        assert d.status == "incomplete" and d.level is None and d.missing == [qid]
    assert decide(TriageInput(answers=all_no())).status == "incomplete"
    assert decide(TriageInput(answers=all_no(), age_years=float("nan"))).status == "incomplete"


def test_no_scan_result_ever_lowers_urgency():
    """Every combination of scan results, alone or with each red flag, at four ages."""
    scans = [
        ScanResult(quality=q, sclera=s, redness=r, white_pupil=f, pupil_difference=f, arcus=f, pterygium=f)
        for q, s, r, f in itertools.product(("ok", "failed"), ("none", "possible", "clear"), ("none", "diffuse", "ring", "patch"), (False, True))
    ]
    for age in (0.03, 5, 30, 70):
        for red_flag in (None, *QUESTION_IDS):
            answers = {**all_no(), red_flag: "yes"} if red_flag else all_no()
            base = decide(TriageInput(answers=answers, age_years=age)).level
            for scan in scans:
                lvl = decide(TriageInput(answers=answers, age_years=age, scan=scan)).level
                assert LEVELS.index(lvl) >= LEVELS.index(base), f"scan lowered {base} to {lvl}"


BANNED = re.compile(r"glaucoma|uveitis|keratitis|conjunctivitis|cancer|retinoblastoma|cataract|jaundice|melanoma|infection|diagnos(is|ed) (of|with)", re.I)


def test_no_decision_text_names_a_disease():
    """Hard rule 1."""
    for c in load_cases():
        d = decide(to_input(c))
        text = " ".join([d.headline, d.safety_net, *(r.text for r in d.reasons), *(n.text for n in d.notes), *(n.text for n in d.first_aid)])
        assert not BANNED.search(text), c["id"]


def test_chemical_gives_rinse_first_aid():
    d = decide(TriageInput(answers={**all_no(), "chemical": "yes"}, age_years=30))
    assert any("Rinse" in n.text for n in d.first_aid)


def test_chemical_with_sharp_injury_is_never_told_to_rinse():
    """Card F07 exception: an open eye injury must not be rinsed."""
    d = decide(TriageInput(answers={**all_no(), "chemical": "yes", "injury": "yes", "injury_sharp_or_fast": "yes"}, age_years=30))
    text = " ".join(n.text for n in d.first_aid)
    assert "do not rinse" in text and not text.startswith("Rinse")


def test_sharp_injury_gives_do_not_press_first_aid():
    d = decide(TriageInput(answers={**all_no(), "injury": "yes", "injury_sharp_or_fast": "yes"}, age_years=30))
    assert any("press" in n.text for n in d.first_aid)


def test_find_care_for_every_level_and_region():
    for region, level in itertools.product(REGIONS, LEVELS):
        c = find_care(level, region)
        assert len(c["text"]) > 10
        assert c["maps_link"].startswith("https://www.google.com/maps/search/")
    assert "998" in find_care("emergency", "UAE")["text"]
    assert "112" in find_care("emergency", "NL")["text"]


def test_follow_up_is_sooner_for_more_urgent_advice():
    t0 = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
    times = [datetime.fromisoformat(schedule_follow_up(lvl, t0)["at"]) for lvl in LEVELS if lvl != "self_care"]
    assert all(later <= earlier for earlier, later in zip(times, times[1:]))
    assert schedule_follow_up("same_day", t0)["repeat_until_seen"] is True


def test_summary_says_ai_and_not_a_diagnosis_and_lists_every_question():
    answers = all_no()
    d = decide(TriageInput(answers=answers, age_years=30))
    s = make_summary(30, answers, d)
    assert "AI assistant" in s and "not a diagnosis" in s
    for q in QUESTIONS:
        assert q.short_en in s


def test_summary_uses_plain_words_for_every_level():
    """The summary is shown to a doctor: no program codes such as "same_day" or "gp_soon"."""
    for qid in (None, "one_eye", "chemical"):
        answers = {**all_no(), qid: "yes"} if qid else all_no()
        for age in (0.03, 30):
            d = decide(TriageInput(answers=answers, age_years=age))
            s = make_summary(age, answers, d)
            assert not any(level in s for level in ("same_day", "gp_soon", "self_care")), s
    for level in LEVELS:
        d = decide(TriageInput(answers=all_no(), age_years=30))
        d.level = level
        assert "_" not in make_summary(30, all_no(), d).split("Advice given:")[1].splitlines()[0]


def test_reasons_never_state_a_timing_that_could_contradict_the_headline():
    """A reason such as "checked the same day" under an emergency headline could make someone wait."""
    for qid in QUESTION_IDS:
        d = decide(TriageInput(answers={**all_no(), qid: "yes"}, age_years=30))
        for r in d.reasons:
            assert not re.search(r"same day|today|within", r.text, re.I), r.text
