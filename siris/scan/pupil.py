"""Card D03: pupil-to-iris ratio, with a confidence gate. No millimetres, no ruler needed.

Method (docs/scan-method.md): inside the iris circle, find the dark central region, fit an ellipse,
and reject results with an implausible shape or too little contrast. In dark eyes the contrast is
often too low; then the result is "could not measure" and question F10 decides.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from siris.scan.geometry import EyeGeometry

MIN_CONTRAST = 0.20  # (iris brightness - pupil brightness) / iris brightness
# Relative contrast alone is misleading in very dark eyes (18 vs 12 grey levels is "33%"),
# so the difference must also be clearly larger than the noise in the iris.
MIN_ABS_DIFFERENCE = 15.0  # grey levels, 0 to 255
NOISE_FACTOR = 3.0  # difference must exceed 3 x the spread of iris brightness
MIN_ROUNDNESS = 0.70  # short axis / long axis of the fitted ellipse
MAX_CENTRE_OFFSET = 0.30  # pupil centre distance from iris centre, as share of iris radius
RATIO_RANGE = (0.12, 0.80)  # plausible pupil radius / iris radius

# Card N12/D03: healthy differences are usually 0.6 mm or less; the iris is about 12 mm across (card N01).
# A ratio difference of 1/12 is about 1 mm. Unvalidated starting value.
DIFFERENCE_THRESHOLD = 1 / 12


@dataclass
class PupilResult:
    measured: bool
    ratio: Optional[float] = None
    contrast: Optional[float] = None
    reason: str = ""


def measure_pupil(image: np.ndarray, eye: EyeGeometry) -> PupilResult:
    gray = cv2.GaussianBlur(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    cx, cy = eye.iris_center
    r = eye.iris_radius
    # Search only the inner part of the iris, away from eyelids and the iris edge.
    search = eye.iris_mask(image.shape, scale=0.85)
    ring = cv2.bitwise_and(eye.iris_mask(image.shape, 0.95), cv2.bitwise_not(eye.iris_mask(image.shape, 0.85)))
    ring &= eye.eye_mask(image.shape)  # exclude parts hidden by eyelids
    if ring.sum() == 0:
        return PupilResult(False, reason="iris edge not visible")

    values = gray[search > 0]
    thresh, _ = cv2.threshold(values.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    dark = np.zeros_like(gray)
    dark[(gray <= thresh) & (search > 0)] = 255
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    contours = [c for c in contours if len(c) >= 5]
    if not contours:
        return PupilResult(False, reason="no dark centre found")

    def distance(c: np.ndarray) -> float:
        m = cv2.moments(c)
        if m["m00"] == 0:
            return float("inf")
        return float(np.hypot(m["m10"] / m["m00"] - cx, m["m01"] / m["m00"] - cy))

    best = min((c for c in contours if cv2.contourArea(c) > 0.01 * np.pi * r * r), key=distance, default=None)
    if best is None:
        return PupilResult(False, reason="dark centre too small")
    (ex, ey), (ax1, ax2), _ = cv2.fitEllipse(best)
    short, long_ = sorted((ax1, ax2))
    pupil_r = (short + long_) / 4
    ratio = pupil_r / r

    pupil_mask = np.zeros_like(gray)
    cv2.ellipse(pupil_mask, ((ex, ey), (ax1 * 0.8, ax2 * 0.8), 0), 255, -1)
    iris_level = float(np.median(gray[ring > 0]))
    pupil_level = float(np.median(gray[pupil_mask > 0])) if pupil_mask.any() else iris_level
    contrast = (iris_level - pupil_level) / max(iris_level, 1.0)
    iris_noise = float(gray[ring > 0].std())
    difference = iris_level - pupil_level

    if contrast < MIN_CONTRAST or difference < max(MIN_ABS_DIFFERENCE, NOISE_FACTOR * iris_noise):
        return PupilResult(False, ratio, contrast, "pupil and iris too similar in this photo")
    if long_ == 0 or short / long_ < MIN_ROUNDNESS:
        return PupilResult(False, ratio, contrast, "pupil outline not round enough")
    if np.hypot(ex - cx, ey - cy) > MAX_CENTRE_OFFSET * r:
        return PupilResult(False, ratio, contrast, "pupil not centred in the iris")
    if not RATIO_RANGE[0] <= ratio <= RATIO_RANGE[1]:
        return PupilResult(False, ratio, contrast, "pupil size implausible")
    return PupilResult(True, round(ratio, 3), round(contrast, 3))


def pupils_differ(a: PupilResult, b: PupilResult) -> Optional[bool]:
    """None when either pupil could not be measured."""
    if not (a.measured and b.measured):
        return None
    return abs(a.ratio - b.ratio) > DIFFERENCE_THRESHOLD
