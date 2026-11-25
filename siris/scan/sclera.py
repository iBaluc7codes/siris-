"""Card D01: how yellow is the white of the eye.

Yellowness is the median b* value (CIELAB yellow-blue axis) of the white of the eye.
Two ways to remove the colour of the room light (docs/scan-method.md):
  1. a white reference (a sheet of paper) in the photo, used to correct the colour balance;
  2. a flash and no-flash pair, subtracted so only the flash light remains.
Without either, Siris never reports "clearly yellow": it asks for a retake with white paper.

THE THRESHOLDS BELOW ARE UNCALIBRATED. They were set on synthetic images only and must be
tuned on real, consented photos with blood bilirubin values before any real use.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np

from siris.scan.geometry import EyeGeometry

UNCALIBRATED_POSSIBLE_B = 12.0
UNCALIBRATED_CLEAR_B = 22.0
MIN_SCLERA_PIXELS = 200


@dataclass
class ScleraResult:
    level: Optional[str]  # "none", "possible", "clear", or None when not measurable
    yellowness: Optional[float] = None
    corrected: bool = False
    reason: str = ""


def _to_linear(img: np.ndarray) -> np.ndarray:
    x = img.astype(np.float64) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _to_srgb(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0.0, 1.0)
    x = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.round(x * 255).astype(np.uint8)


def white_balance(image: np.ndarray, reference_mask: np.ndarray) -> np.ndarray:
    """Scale each colour channel so the white reference becomes neutral grey."""
    lin = _to_linear(image)
    ref = lin[reference_mask > 0].mean(axis=0)
    gains = ref.mean() / np.maximum(ref, 1e-6)
    return _to_srgb(lin * gains)


def ambient_subtracted(flash: np.ndarray, no_flash: np.ndarray) -> np.ndarray:
    """Keep only the light from the flash. Needs both photos taken with the same exposure settings."""
    diff = _to_linear(flash) - _to_linear(no_flash)
    diff = np.clip(diff, 0.0, None)
    peak = np.percentile(diff, 99.5)
    return _to_srgb(diff / max(peak, 1e-6) * 0.9)


def measure_sclera(image: np.ndarray, eye: EyeGeometry, reference_mask: Optional[np.ndarray] = None,
                   colour_corrected: bool = False) -> ScleraResult:
    """`colour_corrected=True` when the image already went through ambient_subtracted()."""
    corrected = colour_corrected
    if reference_mask is not None and reference_mask.any():
        image = white_balance(image, reference_mask)
        corrected = True

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    mask = (eye.sclera_mask(image.shape) > 0) & (gray < 250)  # drop glare
    if mask.sum() < MIN_SCLERA_PIXELS:
        return ScleraResult(None, reason="too little of the white of the eye is visible")
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    yellowness = float(np.median(lab[..., 2][mask].astype(np.float64)) - 128.0)

    if yellowness >= UNCALIBRATED_CLEAR_B and corrected:
        level = "clear"
    elif yellowness >= UNCALIBRATED_POSSIBLE_B:
        level = "possible"
    else:
        level = "none"
    return ScleraResult(level, round(yellowness, 1), corrected)
