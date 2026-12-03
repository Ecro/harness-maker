---
type: baseline-delta
task_slug: hm-diet
created: 2026-12-02
owns: [surface_baseline]
summary: "SPEC-hm-diet's shipped-surface cut: four commands and two Codex skills retired, execute and wrapup lose their retired blocks"
---

# Baseline delta — SPEC-hm-diet

The shipped surface **shrank**: claude 50 891 → 31 259 (−19 632, −38.6%), codex 32 161 → 23 038
(−9 123, −28.4%). It is a cut large enough that `test_a_large_shrink_means_the_baseline_went_stale`
asks for the re-freeze in the same change, so the generator re-froze
`tests/structural/surface_baseline.json` at e223e3101f3c (the `main` commit this task branched
from). `render_sha` and `payload_digest` moved mechanically with the re-freeze.

| variant | command | delta (chars) | cause |
|---|---|---|---|
| claude | `research` | −5 042 | `/hm:research` retired (G3) |
| claude | `health` | −7 514 | `/hm:health` retired (G2) |
| claude | `metrics` | −2 981 | `/hm:metrics` retired (G2) |
| claude | `help` | −1 864 | `/hm:help` retired (G8) |
| claude | `execute` | −1 077 | the second-opinion block and the Second Brain search left (G4, G7); round trips 2 → 1 |
| claude | `wrapup` | −1 154 | intent writes and the Second Brain promote step left (G9, G7) |
| codex | `hm-research` | −5 099 | same as `research` |
| codex | `hm-help` | −1 797 | same as `help` |
| codex | `hm-execute` | −1 070 | same as `execute` |
| codex | `hm-wrapup` | −1 157 | same as `wrapup` |

`make`, `spec` and `uninstall` (and `hm-spec`) did not move.

Per ADR-010 the task that moved the surface owns its attribution. Writing it in the same change
as the re-freeze, with every moved row named, keeps this out of
`ratchet-rebaselined-by-its-own-subject`: the baseline moved because the subject was deleted, not
to make room for growth.
