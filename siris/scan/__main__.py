"""Run the scan on a photo and print the measurements. For testing on your own consented photos.

    python -m siris.scan photo.jpg
    python -m siris.scan photo.jpg --white-card 40,40,200,120      white paper at x,y,width,height
    python -m siris.scan flash.jpg --no-flash noflash.jpg           flash and no-flash pair
    python -m siris.scan photo.jpg --debug out/annotated.png        save a picture of what was measured

Photos and debug pictures stay on this computer. Never commit them (CLAUDE.md hard rule 6).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

import cv2
import numpy as np

from siris.scan.landmarks import find_eyes
from siris.scan.pipeline import analyse
from siris.scan.sclera import ambient_subtracted


def main() -> int:
    p = argparse.ArgumentParser(description="Measure an eye photo.")
    p.add_argument("photo")
    p.add_argument("--white-card", help="x,y,width,height of a white sheet of paper in the photo")
    p.add_argument("--no-flash", help="the same view without flash, taken right after with the same settings")
    p.add_argument("--debug", help="save an annotated picture here")
    a = p.parse_args()

    image = cv2.imread(a.photo)
    if image is None:
        print(f"Could not read {a.photo}", file=sys.stderr)
        return 1
    eyes = find_eyes(image)
    reference = None
    if a.white_card:
        x, y, w, h = (int(v) for v in a.white_card.split(","))
        reference = np.zeros(image.shape[:2], np.uint8)
        reference[y:y + h, x:x + w] = 255
    corrected = False
    measured = image
    if a.no_flash:
        no_flash = cv2.imread(a.no_flash)
        measured, corrected = ambient_subtracted(image, no_flash), True

    report = analyse(measured, eyes, reference, corrected)
    print(json.dumps({
        "eyes_found": len(eyes),
        "scan_result": report.result.to_dict(),
        "retake_advice": report.retake_advice(),
        "quality": [asdict(q) for q in report.quality],
        "pupils": [asdict(x) for x in report.pupils],
        "sclera": [asdict(x) for x in report.sclera],
    }, indent=2))

    if a.debug:
        out = image.copy()
        for e in eyes:
            cv2.polylines(out, [np.round(e.contour).astype(np.int32)], True, (0, 255, 0), 1)
            cv2.circle(out, tuple(round(v) for v in e.iris_center), round(e.iris_radius), (255, 128, 0), 1)
        for e, pr in zip(eyes, report.pupils):
            if pr.measured:
                cv2.circle(out, tuple(round(v) for v in e.iris_center), round(pr.ratio * e.iris_radius), (0, 0, 255), 1)
        cv2.imwrite(a.debug, out)
        print(f"Annotated picture saved to {a.debug}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
