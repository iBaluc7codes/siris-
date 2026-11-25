"""Guards for the MediaPipe part. Detection itself needs the model file and a real face photo."""
from pathlib import Path

import numpy as np
import pytest

mp = pytest.importorskip("mediapipe")

from siris.scan.landmarks import EYES, find_eyes  # noqa: E402


def _points(connections):
    return sorted({x for c in connections for x in (c.start, c.end)})


def test_eye_point_numbers_match_the_installed_mediapipe():
    """If a MediaPipe update renumbers the points, this fails before any wrong measurement."""
    c = mp.tasks.vision.FaceLandmarksConnections
    assert sorted(EYES["a"]["contour"]) == _points(c.FACE_LANDMARKS_RIGHT_EYE)
    assert sorted(EYES["a"]["iris"]) == _points(c.FACE_LANDMARKS_RIGHT_IRIS)
    assert sorted(EYES["b"]["contour"]) == _points(c.FACE_LANDMARKS_LEFT_EYE)
    assert sorted(EYES["b"]["iris"]) == _points(c.FACE_LANDMARKS_LEFT_IRIS)


def test_missing_model_gives_a_clear_message():
    with pytest.raises(FileNotFoundError, match="--download"):
        find_eyes(np.zeros((10, 10, 3), np.uint8), Path("/nonexistent/model.task"))
