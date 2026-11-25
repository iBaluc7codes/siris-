"""Card D07: check the photo before measuring anything. A failed photo changes nothing."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from siris.scan.geometry import EyeGeometry

# Starting values, chosen on synthetic test images. To be tuned on real phone photos (docs/scan-method.md).
MIN_IRIS_RADIUS_PX = 20  # below this, there are too few pixels to measure anything
MIN_SHARPNESS = 25.0  # variance of the Laplacian inside the eye
MIN_BRIGHTNESS = 50  # mean grey value inside the eye, 0 to 255
MAX_BRIGHTNESS = 225
MAX_CLIPPED_FRACTION = 0.15  # share of fully white pixels: glare or overexposure
MIN_OPENNESS = 0.22  # eye height / eye width


@dataclass
class QualityReport:
    ok: bool
    problems: list[str] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)


def check_quality(image: np.ndarray, eye: EyeGeometry) -> QualityReport:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    mask = eye.eye_mask(image.shape) > 0
    problems: list[str] = []
    metrics: dict[str, float] = {}

    metrics["iris_radius_px"] = float(eye.iris_radius)
    if eye.iris_radius < MIN_IRIS_RADIUS_PX:
        problems.append("eye too small in the photo: move the phone closer")

    metrics["openness"] = eye.openness()
    if metrics["openness"] < MIN_OPENNESS:
        problems.append("eye not fully open")

    if mask.sum() == 0:
        return QualityReport(False, problems + ["eye not found"], metrics)

    lap = cv2.Laplacian(gray, cv2.CV_64F)
    metrics["sharpness"] = float(lap[mask].var())
    if metrics["sharpness"] < MIN_SHARPNESS:
        problems.append("photo is blurred: hold still and tap to focus")

    metrics["brightness"] = float(gray[mask].mean())
    if metrics["brightness"] < MIN_BRIGHTNESS:
        problems.append("photo is too dark")
    elif metrics["brightness"] > MAX_BRIGHTNESS:
        problems.append("photo is too bright")

    metrics["clipped_fraction"] = float((gray[mask] >= 250).mean())
    if metrics["clipped_fraction"] > MAX_CLIPPED_FRACTION:
        problems.append("a reflection covers too much of the eye")

    return QualityReport(not problems, problems, metrics)
