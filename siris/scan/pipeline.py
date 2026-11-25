"""The Scan step: photo in, measurements out. The photo itself never leaves this function.

Only what is measured is reported. Signs not built yet (white pupil, arcus, pterygium,
redness pattern) stay empty, so they can never influence the advice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from siris.engine import ScanResult
from siris.scan.geometry import EyeGeometry
from siris.scan.pupil import PupilResult, measure_pupil, pupils_differ
from siris.scan.quality import QualityReport, check_quality
from siris.scan.sclera import ScleraResult, measure_sclera

SCLERA_ORDER = {"none": 0, "possible": 1, "clear": 2}


@dataclass
class ScanReport:
    result: ScanResult
    quality: list[QualityReport] = field(default_factory=list)
    pupils: list[PupilResult] = field(default_factory=list)
    sclera: list[ScleraResult] = field(default_factory=list)

    def retake_advice(self) -> list[str]:
        return sorted({p for q in self.quality for p in q.problems})


def analyse(image: np.ndarray, eyes: list[EyeGeometry], reference_mask: Optional[np.ndarray] = None,
            colour_corrected: bool = False) -> ScanReport:
    if not eyes:
        return ScanReport(ScanResult(quality="failed"))
    quality = [check_quality(image, e) for e in eyes]
    if not all(q.ok for q in quality):
        return ScanReport(ScanResult(quality="failed"), quality=quality)

    pupils = [measure_pupil(image, e) for e in eyes]
    sclera = [measure_sclera(image, e, reference_mask, colour_corrected) for e in eyes]

    levels = [s.level for s in sclera if s.level is not None]
    sclera_level = max(levels, key=SCLERA_ORDER.__getitem__) if levels else None
    difference = pupils_differ(pupils[0], pupils[1]) if len(pupils) == 2 else None

    result = ScanResult(quality="ok", sclera=sclera_level, pupil_difference=difference)
    return ScanReport(result, quality, pupils, sclera)
