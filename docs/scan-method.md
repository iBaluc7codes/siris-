# Siris scan step: method notes

Version 0.2, 25 November 2026. Sections 2 to 4 are now built in Python (`siris/scan/`) and tested on artificial eyes only. Nothing here has been tested on a real photo yet.

**Built so far:** quality gate (`quality.py`), pupil-to-iris ratio with a contrast and shape gate (`pupil.py`), yellowness with white-card correction and flash minus no-flash (`sclera.py`).
**Learned while building:** relative contrast alone let a very dark iris pass as measurable (18 vs 12 grey levels reads as 33%). The pupil gate now also needs an absolute difference of at least 15 grey levels and three times the iris noise.
**Rule added:** without a white reference or flash pair, the sclera result is capped at "possible", because the tests show warm room light alone makes a white sclera read as yellow.

## 1. Finding the eye and iris
- **Use:** MediaPipe Face Landmarker in the browser (Apache 2.0). It returns five points per eye: iris centre and four edge points.
- **Gives:** eye location, iris circle, and a scale reference (the iris).
- **Does not give:** the pupil outline.

## 2. Pupil outline

### What the research says
- Telling pupil from iris is hard in visible light, worst in dark irises. Most earlier phone studies excluded dark irises or performed poorly on them (Barry and Wang, Scientific Reports 2023).
- The published fix is a far-red filter over the camera. That is extra hardware, so it is out of scope.
- A published on-device method segments the pupil, fits an ellipse by least squares, and discards results whose shape is implausible (arXiv 2305.06425).
- No ready-made pupil model was found that is both built for normal phone photos and licensed for commercial use. DeepVOG is GPLv3 and made for infrared head-mounted video, so do not use it. Small CC BY pupil image sets exist on Roboflow (a few hundred images) but their origin is unclear.

### Proposed approach for January (untested)
1. Crop the iris circle from MediaPipe.
2. Inside it, find the dark central region with simple image processing, then fit an ellipse.
3. Report **pupil-to-iris ratio**, not millimetres. No ruler or distance estimate needed.
4. **Confidence gate:** if pupil and iris contrast is too low, or the ellipse is implausible, return "could not measure". Then rely on the pupil question (card F10).
5. Compare left and right eye in the same photo for a size difference.

### Test in the first camera week
- 10 people, light and dark eyes, 3 photos each. Count how often the gate passes and whether the outline looks right by eye.
- If it fails on most dark eyes, show pupil size in the demo only as "supported in light-coloured eyes".

## 3. Yellow sclera

### What the research says
- **Flash and no-flash pair:** the phone screen acts as the flash, the front camera takes one photo with and one without, and the ambient light is subtracted. No colour card needed. In 37 newborns this gave r = 0.75 against blood bilirubin (Outlaw et al., PLoS One 2020, CC BY).
- That method needs a one-time calibration per phone model to be device-independent.
- **Colour chart in the photo:** the standard alternative. A 2023 study in adult cirrhosis patients compared forehead, sclera and lower eyelid using both approaches (Nixon-Hill et al., PLOS Digital Health 2023, DOI 10.1371/journal.pdig.0000357).
- **White paper as reference:** used in a Korean adult study with 80% sensitivity and 92.6% specificity at 1.5 mg/dL (J Pers Med 2021, CC BY).

### Proposed approach for January (untested)
1. Take a screen-flash and no-flash pair with the front camera.
2. Segment the white of the eye using the eyelid landmarks, excluding the iris and bright reflections.
3. Compute a yellowness value from chromaticity (colour ratios), which is less sensitive to brightness and distance.
4. Output three levels only: "no yellow seen", "possibly yellow, retake in daylight", "clearly yellow". Never a bilirubin number.
5. Offer "hold a white sheet of paper next to the eye" as an optional reference.

### Open question
- How much control a mobile browser gives over exposure and white balance, per phone. This decides whether the method works in a web app or needs a native app later. Test early.

## 4. Quality gate (before any measurement)
Reject and ask for a retake when:
- the eye is not fully open or not centred
- the image is blurred
- a reflection covers the pupil or most of the sclera
- the image is too dark or overexposed

## 5. What the scan never does
- It never lowers urgency (rule card R02).
- It never names a disease.
- It never sends the photo off the device by default.
