"""Where the eye is in the photo: the eyelid outline and the iris circle, in pixels."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class EyeGeometry:
    #: Eyelid outline, as (x, y) points in order around the eye.
    contour: np.ndarray
    iris_center: tuple[float, float]
    iris_radius: float

    def eye_mask(self, shape: tuple[int, ...]) -> np.ndarray:
        """Everything between the eyelids."""
        mask = np.zeros(shape[:2], np.uint8)
        cv2.fillPoly(mask, [np.round(self.contour).astype(np.int32)], 255)
        return mask

    def iris_mask(self, shape: tuple[int, ...], scale: float = 1.0) -> np.ndarray:
        mask = np.zeros(shape[:2], np.uint8)
        cx, cy = self.iris_center
        cv2.circle(mask, (round(cx), round(cy)), max(1, round(self.iris_radius * scale)), 255, -1)
        return mask

    def sclera_mask(self, shape: tuple[int, ...]) -> np.ndarray:
        """The white of the eye: between the eyelids, minus the iris and a safety margin around it."""
        return cv2.bitwise_and(self.eye_mask(shape), cv2.bitwise_not(self.iris_mask(shape, scale=1.15)))

    def openness(self) -> float:
        """Eye height divided by eye width. A closed eye is close to 0."""
        xs, ys = self.contour[:, 0], self.contour[:, 1]
        width = float(xs.max() - xs.min())
        return float(ys.max() - ys.min()) / width if width > 0 else 0.0


def order_contour(points: np.ndarray) -> np.ndarray:
    """Sort points by angle around their centre, so they form an outline."""
    c = points.mean(axis=0)
    angles = np.arctan2(points[:, 1] - c[1], points[:, 0] - c[0])
    return points[np.argsort(angles)]
