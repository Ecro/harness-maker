---
type: plan
task_slug: hm-diet
status: planning
created: 2026-12-02
spec: "[[SPEC-hm-diet]]"
summary: "Delete the eight retired groups and unwire observability, in dependency order, behind AC tests written first."
---

# PLAN — hm-diet

- Phase 1 — shared helpers: move `resolve_base_root`, `_git_stdout`, `resolve_marker_root` to `harness_maker/repo_root.py`; repoint importers. scope: src imports only. exit: `uv run pytest tests/unit -q -x -k "base_root or marker_root"`. risk: an import cycle. rollback: revert the phase.
- Phase 2 — G1 autopilot/loop residue, G4 second opinion, G5 check security/CVE/mutation, G7 Second Brain, G9 intent: delete modules, stub retired hook entry points, drop CLI commands/flags, digest keys, `next_stage` → spec. scope: src + their tests + old SPEC ACs retired. exit: `uv run pytest tests/unit -q -x`. risk: hidden importer. rollback: revert the phase.
- Phase 3 — G2 health/metrics/rubrics, G3 research, G6 hooks, G8 make options/permission_gate/help: retire templates via `RETIRED_COMMANDS`/`RETIRED_SKILLS`/`RETIRED_AGENTS`, retired hook invocations, inert keys; Maker, CLAUDE.md, AGENTS.md, help removal. scope: templates, synthesize, render, inert_keys, cli, interview. exit: `uv run pytest tests/render tests/snapshot -q`. risk: surface-budget and snapshot baselines. rollback: revert the phase.
- Phase 4 — docs and baselines: README(.ko), HOW-IT-WORKS(.ko), ARCHITECTURE, CLAUDE.md, docs/reference, CHANGELOG [Unreleased]; refold snapshot/size baselines (shrink only). exit: `uv run hm check --slug hm-diet`. risk: stale doc claims. rollback: revert the phase.

## 🚧 Contract Boundaries

### Do not change

- src/harness_maker/templates/agents/spec-validator.md.j2
- src/harness_maker/light_lane.py
- src/harness_maker/loop_marker.py
- src/harness_maker/gates/worktree_gate.py
- src/harness_maker/conditional_router.py
- src/harness_maker/review_effect.py

## ADRs

- ADR-001: One SPEC, one squash commit, one PR. **Decided by:** agent (SPEC Refinement Decisions)
- ADR-002: harness.yaml schema keeps every retired key; `inert_keys` warns on a non-default value. **Decided by:** user (SPEC approval, IRR-002)
- ADR-003: Retired hook modules stay as exit-0 stubs. **Decided by:** agent (existing stub contract)
- ADR-004: Observability analyzers stay in the package, unwired. **Decided by:** user (card "개발용만 남김")
- ADR-005: Tests of deleted modules are deleted with them; old SPEC ACs bound to them are retired with `hm spec_machine retire --by hm-diet`. **Decided by:** agent (SPEC Constraints)
- ADR-006: `spec-validator_body.md.j2` left the Do-not-change list during execute: its only change is
  deleting the block gated on `second_opinion.models` (G4); the validator's own rules are untouched.
  **Decided by:** agent (G4 card + AC-002)
- ADR-007: Stop's `worktree span-end` hook stays (SPEC Refinement Decisions, execute amendment): Maker's
  `interrupted` signal reads its `end` rows. **Decided by:** agent (no-regression value; reported to the user)
- ADR-008: `autonomy.level` and `--autonomy-level` stay live (SPEC Refinement Decisions, execute amendment):
  `hm check` self-approves only at `auto_full`, and the bench renders with that flag to run unattended;
  `--autonomy-persistent` goes instead. **Decided by:** agent (bench must keep working; reported to the user)
- ADR-009: `review_effect.py` changes one import, `resolve_base_root` from the deleted `second_opinion_invoke` to `git_root` (same function); allows: `src/harness_maker/review_effect.py`. **Decided by:** user (card "import 한 줄 허용", 2026-12-03)
