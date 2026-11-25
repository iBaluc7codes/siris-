"""Find both eyes in a photo with MediaPipe Face Landmarker (Apache 2.0), on the device.

Needs the model file. It is not in the repo; download it once with:
    python -m siris.scan.landmarks --download
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

import numpy as np

from siris import REPO_ROOT
from siris.scan.geometry import EyeGeometry, order_contour

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
MODEL_PATH = REPO_ROOT / "models" / "face_landmarker.task"

# Point numbers from mediapipe.tasks.vision.FaceLandmarksConnections (checked on mediapipe 1.2.3).
EYES = {
    "a": {"contour": [7, 33, 133, 144, 145, 153, 154, 155, 157, 158, 159, 160, 161, 163, 173, 246], "iris": [469, 470, 471, 472]},
    "b": {"contour": [249, 263, 362, 373, 374, 380, 381, 382, 384, 385, 386, 387, 388, 390, 398, 466], "iris": [474, 475, 476, 477]},
}


def download_model(path: Path = MODEL_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(MODEL_URL, path)
    return path


def find_eyes(image_bgr: np.ndarray, model_path: Path = MODEL_PATH) -> list[EyeGeometry]:
    """Returns the eyes found, ordered left to right as they appear in the photo. Empty if no face."""
    import mediapipe as mp

    if not model_path.exists():
        raise FileNotFoundError(f"Model not found at {model_path}. Run: python -m siris.scan.landmarks --download")
    options = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)), num_faces=1
    )
    rgb = image_bgr[..., ::-1].copy()
    with mp.tasks.vision.FaceLandmarker.create_from_options(options) as landmarker:
        result = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.face_landmarks:
        return []
    h, w = image_bgr.shape[:2]
    pts = np.array([[p.x * w, p.y * h] for p in result.face_landmarks[0]])
    eyes = []
    for spec in EYES.values():
        iris = pts[spec["iris"]]
        centre = iris.mean(axis=0)
        radius = float(np.linalg.norm(iris - centre, axis=1).mean())
        eyes.append(EyeGeometry(order_contour(pts[spec["contour"]]), (float(centre[0]), float(centre[1])), radius))
    return sorted(eyes, key=lambda e: e.iris_center[0])


if __name__ == "__main__":
    if "--download" in sys.argv:
        print(f"Saved to {download_model()}")
