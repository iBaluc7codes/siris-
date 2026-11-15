# Third-party code and models

Every library or model Siris uses, with its licence. Add a row before adding a dependency (CLAUDE.md hard rule 8).

| Name | Version | Used for | Licence | Commercial use |
|---|---|---|---|---|
| Node.js (`node:test`, `node:fs`, `node:readline`) | 22.18 or newer | Engine, tests, try-out | MIT | Yes |
| `@anthropic-ai/claude-agent-sdk` | 0.3.325 | Agent loop and custom tools | "See licence in README" (Anthropic terms) | Under Anthropic's commercial terms; read before launch |
| `@anthropic-ai/sdk` | 1.8.0 | Required by the Agent SDK | Apache-2.0 | Yes |
| `@modelcontextprotocol/sdk` | 1.32.2 | Required by the Agent SDK | MIT | Yes |
| `zod` | 4.6.7 | Tool input checking | MIT | Yes |
| `typescript` (dev only) | 7.0.2 | Type checking | Apache-2.0 | Yes |
| `@types/node` (dev only) | 22.20.5 | Type checking | MIT | Yes |

Planned, not yet added:

| Name | Used for | Licence | Commercial use |
|---|---|---|---|
| MediaPipe Face Landmarker (`@mediapipe/tasks-vision`) | Finding the eye and iris on the device | Apache 2.0 | Yes |

Rejected:

| Name | Reason |
|---|---|
| DeepVOG | GPLv3, built for infrared head-mounted video |
