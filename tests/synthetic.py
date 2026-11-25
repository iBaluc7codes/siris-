"""Draws simple artificial eyes for testing the scan code.

These prove the code does what it should on known inputs. They prove nothing about accuracy
on real eyes; that needs consented phone photos (docs/scan-method.md).
"""
from __future__ import annotations

import cv2
import numpy as np

from siris.scan.geometry import EyeGeometry

SKIN = (120, 150, 190)  # BGR
WHITE_SCLERA = (232, 234, 236)
YELLOW_SCLERA = (110, 205, 235)
BLUE_IRIS = (170, 120, 70)
BROWN_IRIS = (40, 70, 110)
DARK_BROWN_IRIS = (14, 18, 24)
PUPIL = (12, 12, 12)


def draw_eye(img: np.ndarray, centre: tuple[int, int], iris_r: int = 60, pupil_ratio: float = 0.35,
             sclera=WHITE_SCLERA, iris=BLUE_IRIS, open_ratio: float = 0.55, texture: bool = True,
             rng: np.random.Generator | None = None) -> EyeGeometry:
    rng = rng or np.random.default_rng(0)
    cx, cy = centre
    half_w, half_h = int(iris_r * 2.2), int(iris_r * 2.2 * open_ratio)
    t = np.linspace(0, 2 * np.pi, 32, endpoint=False)
    contour = np.stack([cx + half_w * np.cos(t), cy + half_h * np.sin(t)], axis=1)
    eye_mask = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(eye_mask, [contour.astype(np.int32)], 255)
    img[eye_mask > 0] = sclera
    iris_layer = img.copy()
    cv2.circle(iris_layer, centre, iris_r, iris, -1)
    if texture:  # radial streaks so the iris is not a flat colour
        for a in np.linspace(0, 2 * np.pi, 48, endpoint=False):
            r0 = iris_r * pupil_ratio * 1.2
            p1 = (int(cx + r0 * np.cos(a)), int(cy + r0 * np.sin(a)))
            p2 = (int(cx + iris_r * 0.95 * np.cos(a)), int(cy + iris_r * 0.95 * np.sin(a)))
            shade = tuple(int(c * 0.85) for c in iris)
            cv2.line(iris_layer, p1, p2, shade, 2)
    cv2.circle(iris_layer, centre, int(iris_r * pupil_ratio), PUPIL, -1)
    img[eye_mask > 0] = iris_layer[eye_mask > 0]
    return EyeGeometry(contour, (float(cx), float(cy)), float(iris_r))


def face(width: int = 900, height: int = 400, left_ratio: float = 0.35, right_ratio: float = 0.35,
         sclera=WHITE_SCLERA, iris=BLUE_IRIS, iris_r: int = 60, open_ratio: float = 0.55,
         noise: float = 4.0, seed: int = 0) -> tuple[np.ndarray, list[EyeGeometry]]:
    rng = np.random.default_rng(seed)
    img = np.full((height, width, 3), SKIN, np.uint8)
    eyes = [
        draw_eye(img, (width // 4, height // 2), iris_r, left_ratio, sclera, iris, open_ratio, rng=rng),
        draw_eye(img, (3 * width // 4, height // 2), iris_r, right_ratio, sclera, iris, open_ratio, rng=rng),
    ]
    img = np.clip(img.astype(np.float64) + rng.normal(0, noise, img.shape), 0, 255).astype(np.uint8)
    return img, eyes


def add_white_card(img: np.ndarray) -> np.ndarray:
    """A white sheet of paper in the top-left corner. Returns its mask."""
    mask = np.zeros(img.shape[:2], np.uint8)
    cv2.rectangle(mask, (10, 10), (110, 70), 255, -1)
    img[mask > 0] = (240, 240, 240)
    return mask


def colour_cast(img: np.ndarray, gains_bgr=(0.70, 0.92, 1.0)) -> np.ndarray:
    """Simulate warm (yellowish) room light, applied in linear light like a real light source."""
    lin = (img.astype(np.float64) / 255.0) ** 2.2
    lin *= np.array(gains_bgr)
    return np.clip(lin ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
