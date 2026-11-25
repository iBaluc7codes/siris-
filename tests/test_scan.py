"""Scan step on synthetic eyes. Proves the code works on known inputs, not clinical accuracy."""
import cv2
import numpy as np
import pytest

from siris.engine import LEVELS, QUESTION_IDS, TriageInput, decide
from siris.scan import ambient_subtracted, analyse, check_quality, measure_pupil, measure_sclera
from siris.scan.geometry import EyeGeometry
from tests.synthetic import BROWN_IRIS, DARK_BROWN_IRIS, YELLOW_SCLERA, add_white_card, colour_cast, face


# Quality gate (card D07)

def test_clear_photo_passes_quality():
    img, eyes = face()
    assert all(check_quality(img, e).ok for e in eyes)


def test_blurred_photo_fails():
    img, eyes = face()
    blurred = cv2.GaussianBlur(img, (0, 0), 6)
    q = check_quality(blurred, eyes[0])
    assert not q.ok and any("blurred" in p for p in q.problems)


def test_dark_photo_fails():
    img, eyes = face()
    q = check_quality((img * 0.15).astype(np.uint8), eyes[0])
    assert not q.ok and any("too dark" in p for p in q.problems)


def test_tiny_eye_fails():
    img, eyes = face(iris_r=12)
    assert any("too small" in p for p in check_quality(img, eyes[0]).problems)


def test_closed_eye_fails():
    img, eyes = face(open_ratio=0.12)
    assert any("not fully open" in p for p in check_quality(img, eyes[0]).problems)


def test_glare_fails():
    img, eyes = face()
    cx, cy = map(int, eyes[0].iris_center)
    cv2.circle(img, (cx, cy), 90, (255, 255, 255), -1)
    assert any("reflection" in p for p in check_quality(img, eyes[0]).problems)


# Pupil (card D03)

@pytest.mark.parametrize("ratio", [0.25, 0.35, 0.5, 0.65])
def test_pupil_ratio_is_measured_within_0_03(ratio):
    img, eyes = face(left_ratio=ratio, right_ratio=ratio)
    p = measure_pupil(img, eyes[0])
    assert p.measured, p.reason
    assert abs(p.ratio - ratio) <= 0.03, p.ratio


def test_pupil_in_brown_iris_is_measured():
    img, eyes = face(iris=BROWN_IRIS)
    assert measure_pupil(img, eyes[0]).measured


def test_pupil_in_very_dark_iris_is_not_measured():
    """Card N14 / D03: when pupil and iris look alike, say so instead of guessing."""
    img, eyes = face(iris=DARK_BROWN_IRIS)
    p = measure_pupil(img, eyes[0])
    assert not p.measured and "similar" in p.reason


def test_unequal_pupils_are_flagged():
    img, eyes = face(left_ratio=0.30, right_ratio=0.48)
    assert analyse(img, eyes).result.pupil_difference is True


def test_nearly_equal_pupils_are_not_flagged():
    img, eyes = face(left_ratio=0.33, right_ratio=0.36)
    assert analyse(img, eyes).result.pupil_difference is False


def test_dark_irises_give_no_pupil_verdict():
    img, eyes = face(iris=DARK_BROWN_IRIS)
    assert analyse(img, eyes).result.pupil_difference is None


# Sclera (card D01)

def test_white_sclera_reads_none():
    img, eyes = face()
    assert measure_sclera(img, eyes[0]).level == "none"


def test_yellow_sclera_without_reference_is_only_possible():
    """Without colour correction Siris never says 'clearly yellow'."""
    img, eyes = face(sclera=YELLOW_SCLERA)
    assert measure_sclera(img, eyes[0]).level == "possible"


def test_yellow_sclera_with_white_card_reads_clear():
    img, eyes = face(sclera=YELLOW_SCLERA)
    card = add_white_card(img)
    assert measure_sclera(img, eyes[0], card).level == "clear"


def test_warm_room_light_fools_the_uncorrected_reading():
    """Documents the known problem: yellow light makes a white sclera look yellow."""
    img, eyes = face()
    warm = colour_cast(img)
    assert measure_sclera(warm, eyes[0]).level in ("possible", "clear")


def test_white_card_removes_warm_room_light():
    img, eyes = face()
    card = add_white_card(img)
    warm = colour_cast(img)
    assert measure_sclera(warm, eyes[0], card).level == "none"


def test_white_card_keeps_a_yellow_sclera_yellow_under_warm_light():
    img, eyes = face(sclera=YELLOW_SCLERA)
    card = add_white_card(img)
    warm = colour_cast(img)
    assert measure_sclera(warm, eyes[0], card).level == "clear"


def test_flash_minus_no_flash_removes_warm_room_light():
    """Flash photo = flash light + room light; no-flash photo = room light only."""
    base, eyes = face(noise=0)
    lin = (base.astype(np.float64) / 255) ** 2.2
    room = lin * np.array([0.20, 0.32, 0.40])  # dim warm room light
    flash_light = lin * 0.55  # neutral flash
    to8 = lambda x: np.clip(x ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)  # noqa: E731
    flash_img, no_flash_img = to8(room + flash_light), to8(room)
    assert measure_sclera(no_flash_img, eyes[0]).level != "none"  # the room light alone looks yellow
    clean = ambient_subtracted(flash_img, no_flash_img)
    assert measure_sclera(clean, eyes[0], colour_corrected=True).level == "none"


def test_eye_with_little_white_visible_gives_no_verdict():
    img, eyes = face()
    centre = np.array(eyes[0].iris_center)
    tiny_contour = centre + np.array([[5, 0], [0, 5], [-5, 0], [0, -5]])
    tiny = EyeGeometry(tiny_contour, eyes[0].iris_center, 60)
    assert measure_sclera(img, tiny).level is None


# Pipeline and the engine

def test_failed_photo_reports_nothing_but_failed():
    img, eyes = face()
    report = analyse(cv2.GaussianBlur(img, (0, 0), 6), eyes)
    assert report.result.to_dict() == {"quality": "failed"}
    assert report.retake_advice()


def test_scan_only_reports_what_it_measures():
    """White pupil, arcus, pterygium and redness are not built yet and must stay empty."""
    img, eyes = face()
    r = analyse(img, eyes).result
    assert r.white_pupil is None and r.arcus is None and r.pterygium is None and r.redness is None


def test_no_eyes_found_is_a_failed_scan():
    img, _ = face()
    assert analyse(img, []).result.quality == "failed"


def test_real_scan_output_never_lowers_urgency():
    """Hard rule 4, end to end: photo -> scan -> engine."""
    img, eyes = face(sclera=YELLOW_SCLERA, left_ratio=0.3, right_ratio=0.5)
    card = add_white_card(img)
    scan = analyse(img, eyes, card).result
    for qid in QUESTION_IDS:
        answers = {q: "no" for q in QUESTION_IDS} | {qid: "yes"}
        base = decide(TriageInput(answers, 30)).level
        with_scan = decide(TriageInput(answers, 30, scan)).level
        assert LEVELS.index(with_scan) >= LEVELS.index(base)


def test_yellow_scan_reaches_the_engine():
    img, eyes = face(sclera=YELLOW_SCLERA)
    card = add_white_card(img)
    scan = analyse(img, eyes, card).result
    d = decide(TriageInput({q: "no" for q in QUESTION_IDS}, 50, scan))
    assert d.level == "gp_soon" and "D01" in d.cards
