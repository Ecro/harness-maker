---
type: review
task_slug: hm-diet
status: APPROVED
created: 2026-12-03
reviewers_invoked: [code-reviewer]
consensus_method: single
---

# REVIEW — SPEC-hm-diet

One code-reviewer pass over the production diff (`src`, `commands`, plugin manifests) and the
deleted files, against `e223e310`. Tests were out of scope for the reviewer: the full suite,
ruff, mypy `--strict` and the boundary suite (40, live tests included) already passed.

The reviewer also imported every `harness_maker` module, rendered fresh Production and Side
harnesses (claude-code + codex), and ran this tree's `make --update` twice over a project
rendered by HEAD with user edits added.

## Result

No P0. Two P1 and seven P2, all fixed in this change. Categories 1 (live code reaching a deleted
module) and 4 (behaviour the Non-Goals keep) had no findings. The upgrade path's core held:
pristine retired files swept, edited ones kept, the `permission_gate` and PreCompact entries
gone, Stop `span-end` kept, a 0.67 `harness.yaml` loads.

## Findings

| # | Sev | Finding | Fix | Disposition |
|---|---|---|---|---|
| 1 | P1 | `readiness.py` still required a `research` stage command, so every `make` printed a P0 `Missing stage command(s): research` that no re-render could clear. | The stage set is `{spec, execute, wrapup}`. | accepted |
| 2 | P1 | `make`'s install summary and scan footer told the user to run `/hm:health` (cli.py ×4, `ai_readiness`, two `readiness` remedies). | Lines removed or pointed at `hm check --slug <slug> --harness`. | accepted |
| 3 | P2 | `sessionid_envfile_probe_wired` fired in every Claude session with a remedy ("re-render so /hm:health passes --session-id") no one could meet. | The unknown state emits nothing; the live/degraded states are unchanged. Tests updated. | accepted |
| 4 | P2 | The stage-delegate's receipt prompt still asked for Second Brain promotion fields; `wrapup_receipt --vault` turned every promoted claim into a mismatch. | Promotion fields and their rules left the prompt; `--vault` removed (`vault_checked` stays in the output as `null`). | accepted |
| 5 | P2 | The rendered `observability/dashboard.md` still named `/hm:health`. | Reworded. | accepted |
| 6 | P2 | A default 0.67 install listed the four hm-diet skills in `skills.*`, so every later `make` warned about values the user never chose. | `inert_keys` skips those four (`HM_DIET_DEFAULT_SKILLS`); 0.64.0 names still warn. New test in `test_hm_diet_cli.py`. | accepted |
| 7 | P2 | The orphan sweep printed `KEPT .claude/intent.yaml`, then the skeleton retirement deleted it. | The skeleton retirement runs before the sweep. | accepted |
| 8 | P2 | A comment said bare `codex exec` / `agy` grants stay, while the literal prune removes them. | Kept the prune (the harness shipped them only for the voters); comment corrected. CHANGELOG names both. | accepted |
| 9 | P2 | `wrapup_brief` still appended a `delegation_ledger` row on every `/hm:wrapup`, writing observability into user projects (G6). | The append is gone; the ledger module stays for development use. | accepted |

## Notes

### Also removed while fixing the suite

`codex_adapter` and the HTTP `cache` module were left unreachable by the removals
(`test_dead_modules` AC-003); both went with their tests. The `toolchains` row left `make`'s
disclosure table because nothing reads the key any more; seeding it is untouched (follow-up).

### Do-not-change crossing

`hm check` crosses the PLAN's Do-not-change entry `src/harness_maker/review_effect.py`: one import
moved from the deleted `second_opinion_invoke` to `git_root` (same function). The crossing needs a
user-decided `allows:`: the DRI allowed it on a card (PLAN ADR-009).
