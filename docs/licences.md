# Third-party code and models

Every library or model Siris uses, with its licence. Add a row before adding a dependency (CLAUDE.md hard rule 8).

| Name | Version | Used for | Licence | Commercial use |
|---|---|---|---|---|
| Python | 3.11 or newer | Everything | PSF | Yes |
| `numpy` | 2.5.5 | Image maths | BSD-3-Clause | Yes |
| `opencv-python-headless` | 5.1.0.95 | Quality check, pupil outline, colour | Apache-2.0 (OpenCV); check bundled codecs before shipping binaries | Yes |
| `claude-agent-sdk` | 0.2.189 | Agent loop and custom tools | MIT (package); use of Claude is under Anthropic's commercial terms | Yes |
| `mediapipe` | 1.2.3 | Finding the eyes and iris | Apache-2.0 | Yes |
| MediaPipe Face Landmarker model (`face_landmarker.task`) | float16 v1 | Finding the eyes and iris | Apache-2.0 (SOURCES.md section E; recheck the model card before launch) | Yes |
| `pytest` (dev only) | 9.2.0 | Tests | MIT | Yes |
| `pyyaml` (dev only) | latest | Checking card frontmatter | MIT | Yes |

Rejected:

| Name | Reason |
|---|---|
| DeepVOG | GPLv3, built for infrared head-mounted video |
