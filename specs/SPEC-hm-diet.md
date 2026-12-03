---
type: spec
task_slug: hm-diet
status: approved
created: 2026-12-02
tags: [harness-maker, spec, cleanup, retire, templates, cli]
test_framework: pytest
interview_rounds: 1
summary: "Retire eight feature groups the DRI chose to cut (autopilot/loop residue, health/metrics/rubrics, /hm:research, second opinion, hm check security/CVE/mutation, Second Brain, make options + permission_gate + /hm:help, intent layer) and take observability out of the rendered harness; the spec/execute/wrapup core, Maker, spec-validator and the review extras stay."
---

# SPEC — hm-diet (cut what is outside hm's core)

## Intent

On 2026-12-02 the DRI asked which hm features are "better just removed", then widened the ask
("딸랑 이 3개???"): keep only what the model does not and will not do (the seven hm-only
functions: cross-session memory, full-test gate, forced review, human approval + IRR locks,
accumulating SPEC/tests, per-task worktree, understanding delta) plus the DRI's stated values
(SDD/TDD, ask ambiguities first, easy human understanding, quality/cost/time, no regressions,
usable on commercial projects). Thirteen decision cards were answered 15:05–15:11Z:

| Group | DRI choice |
|---|---|
| G1 retired autopilot / loop residue | remove |
| spec-validator | **keep** |
| G2 `/hm:health`, `/hm:metrics`, rubric skills and audits | remove |
| G3 `/hm:research` stage | remove |
| G4 second opinion (codex / antigravity, code-verifier, consensus-arbiter, ledgers) | remove |
| lens reviewers, router, trajectory-monitor, review_effect, stage-delegate, judgment AC, proposals/feedback | **keep** |
| G5 `hm check` security scan, CVE lookup, mutation | remove |
| G6 observability and cost instrumentation | out of the rendered harness, kept as dev tooling |
| G7 Second Brain promotion | remove |
| G8 make options (`--add/--remove/--promote/--add-domain`, `ref_folders`, `sibling_repos`, `interview.deep_gate`), `permission_gate` hook, `/hm:help` | remove |
| Maker | **keep** |
| G9 intent layer | remove |
| switch the pipeline to lean-harness style | **not now**; re-measure after this cut |

Evidence behind the cards (thread "hm에서 불필요한 기능 제거"): lean-harness kept 11 of hm's 37
main features and matched or beat hm on the same-day saga (lean ahead 5, tie 4, hm ahead 2, n=1);
R4 regressions were 0 for every gated arm, so the full-test gate, not the security section,
stopped them. G1 code has been unreachable from any rendered surface since 0.64.0. G2, G3, G4,
G5, G7, G8 and G9 have no measurement showing an outcome change.

## Outcomes

- A fresh render loses the retired files (AC-001) and every mention of the retired surface (AC-002).
- `settings.json` runs three hooks: `worktree_gate`, `sessionid_envfile` and Stop's
  `worktree span-end` (AC-003), plus `spec_gate` at strictness `block` (Production's default). `spec_gate` still renders when `spec.strictness: block`.
- Upgrading a 0.67 harness removes the retired files it can prove pristine and the shipped hook
  entries, and keeps user edits (AC-004).
- A host that still fires a retired hook command gets exit 0 and no output (AC-005).
- The CLI no longer offers the removed modules, flags and subcommands (AC-006, AC-007).
- An old `harness.yaml` still loads; a retired key set to a non-default value warns once, stays
  inert, and survives `make --update` (AC-008, AC-012).
- `hm check` reports only its approval, gates, ac, review, contract (and `--harness`) sections
  (AC-009).
- Maker routes an unclear ask to spec and has no goals route (AC-010); the digest has no
  `autopilot` or `intents` key and sends a new task to spec (AC-011).
- Source shrinks by roughly 20,000 lines; tests shrink accordingly.

## In-Scope Scenarios

- **S1 (normal).** Given a new project, when `make` renders Side, Production, or Production with
  second opinion (`codex`) and a Second Brain vault turned on (0.67: by flags; HEAD: by a
  `harness.yaml` that sets those keys, then `make --update`), then HEAD's render is the
  0.67 path set minus the retired paths, and no rendered file names a retired command or module.
- **S2 (normal).** Given that render, when the session runs, then only `worktree_gate`
  (Write/Edit/MultiEdit) and `sessionid_envfile` (SessionStart) hooks fire.
- **S3 (edge, brownfield).** Given a pristine 0.67 render with a user hook added to `Stop`, when
  HEAD's `make --update` runs, then the retired files are deleted, the shipped `permission_gate`
  entries and the PreCompact `span-end` entries are removed, Stop's `span-end` stays, and the
  user's hook stays. A retired file the user edited
  is kept.
- **S4 (failure).** Given a `settings.json` that was never re-rendered, when the host fires
  `python -m harness_maker.gates.permission_gate` (with or without its flag), `…hooks.autopilot_autoarm`,
  or `…hooks.loop_gate --mode stop-hook`, then each exits 0 and writes
  nothing.
- **S5 (failure).** Given a 0.67 `harness.yaml` that sets `second_opinion.models`,
  `second_brain.enabled`, `ref_folders`, `sibling_repos` and `loop.enabled`, when
  `make --update` runs, then it exits 0, prints one inert warning per key, and the re-rendered
  `harness.yaml` still holds the values.
- **S6 (failure).** Given a script calling `hm intent …`, `hm second_brain …`,
  `hm autopilot …` or `harness-maker make --add-domain x`, when it runs, then it exits non-zero
  with the CLI's own unknown-module / no-such-option error.

## Non-Goals

- spec-validator, the lens reviewers, `conditional_router`, trajectory-monitor, `review_effect`,
  `review_churn`, stage-delegate (wrapup delegation), judgment ACs + judgment-reviewer + the
  rubric loader, proposals and feedback: kept by the DRI. `.claude/rubrics/` stays the place a
  judgment AC's rubric lives; only the four shipped rubric files stop rendering.
- Maker and its Advance rule; the spec / execute / wrapup stages; `hm check`'s remaining
  sections; the worktree lifecycle and `worktree_gate`; `light_lane` (still read by `hm check`'s
  no-CI fallback); `loop_marker` and the flag-off worktree defense.
- The Codex target.
- `harness.yaml` schema: no key is deleted (S5). Removing the keys is a later, separate change.
- The dev analyzers (`economics`, `context_composition`, `cache_diagnostics`, `stage_agent_ledger`,
  `delegation_ledger`, `run_classify`, `stage_spans`) stay importable for hm's own benches; only
  their wiring into rendered files and hooks goes. `task-preflight` keeps writing its span line.
- This repo's own `.claude/intent.yaml` stays as a plain file; nothing reads it.
- No version bump, no release, no lean-harness switch.

## Constraints

| Constraint | Value |
|---|---|
| Test framework | pytest (mandatory) |
| Retirement path | existing mechanisms only: `synthesize.RETIRED_SKILLS` / `RETIRED_COMMANDS` / `RETIRED_AGENTS`, the orphan sweep, `render._HARNESS_RETIRED_HOOK_INVOCATIONS`, `inert_keys` |
| Kept user copies | a retired hook's `python -m` entry point stays as an exit-0 stub |
| Old SPEC ACs | ACs whose behaviour is removed are retired with `hm spec_machine retire --by hm-diet`; none is edited to pass |
| Surface budgets | may only shrink; Maker ≤ 4,689 chars |
| Docs | README (en, ko), HOW-IT-WORKS (en, ko), ARCHITECTURE, CLAUDE.md and `docs/reference/*` describe what remains |

## Irreversible Decisions

| id | decision | category | rationale | source |
|---|---|---|---|---|
| IRR-001 | Remove the `/hm:research`, `/hm:health`, `/hm:metrics`, `/hm:help` commands (and Codex `$hm-research`, `$hm-help`), the `hm` modules `autopilot`, `autopilot_caps`, `autopilot_ledger`, `iter_receipts`, `second_opinion_invoke`, `second_opinion_oracle`, `verifier_discrimination`, `codex_ledger`, `second_brain`, `intent`, `intent_cli`, `intent_migrate`, `refdocs_index`, the CLI subcommands `health`, `security-scan`, `configure-second-brain`, `autopilot`, and the `make` options `--add`, `--remove`, `--promote`, `--add-domain`, `--audit`, `--ref-folders`, `--sibling-repos`, `--second-brain-vault-path`, `--second-brain-project-id`, `--second-opinion-models`, `--autonomy-persistent`; `hm check --mutation` goes too. | public API/CLI contract | A script or habit that calls them breaks on upgrade. The DRI chose each removal on a card; restoring one means reverting this change. | spec |
| IRR-002 | `hm world_model digest` drops its `autopilot` and `intents` keys, and the rendered `harness.yaml` keeps but no longer acts on `second_opinion`, `second_brain`, `ref_folders`, `sibling_repos`, `loop`, `interview.deep_gate`. | schema/file format/storage layout | The digest is read by Maker only, which changes in the same commit; the yaml keys stay parseable so old files load (S5). | spec |

## Acceptance Criteria

### AC-001: A fresh render is the 0.67 path set minus the retired paths

For each arm in `tests/fixtures/hm_diet/render_paths_067.json` (Side, Production,
Production-all-on; locale en; targets `claude-code,codex`), HEAD's rendered path set equals the
fixture's set minus `RETIRED_PATHS`: `.claude/commands/hm/{research,health,metrics,help}.md`,
`.agents/skills/{hm-research,hm-help}/SKILL.md`, the `SKILL.md` (and Codex
`agents/openai.yaml`) of `agent-quality-rubric`, `ai-readiness-rubric`, `context-linter`,
`intent-layer`, `second-opinion-gate` under `.claude/skills/` and `.agents/skills/`,
`{.claude/agents/*.md,.codex/agents/*.toml}` for `code-verifier` and `consensus-arbiter`,
`.claude/rubrics/{agent_prompt,claude_md,repair_guard_force,skill}.yaml`,
`.claude/schemas/second-opinion-finding.schema.json` and `.claude/intent.yaml`.

### AC-002: No rendered file names the retired surface

In every file of every AC-001 arm except `.claude/harness.yaml` (which keeps retired keys, IRR-002)
and `.gitignore` (which keeps the `.claude/.hm-autopilot*` glob so leftover markers are never staged),
none of these strings occurs: `/hm:research`, `$hm-research`,
`/hm:health`, `/hm:metrics`, `/hm:help`, `$hm-help`, `second_opinion`, `second_brain`,
`hm intent`, `intent-layer`, `permission_gate`, `autopilot`, `delegation_ledger`,
`refdocs`, `sibling_repos`. The kept surface is still there: `/hm:spec`, `/hm:execute`,
`/hm:wrapup`, `spec-validator`, `project-knowledge`, `hm check`.

### AC-003: The rendered harness runs exactly three hooks

The commands under `.claude/settings.json`'s `hooks` are exactly
`{("PreToolUse", "Write|Edit|MultiEdit", worktree_gate), ("SessionStart", None, sessionid_envfile),
("Stop", None, worktree span-end)}`, plus `("PreToolUse", "Write|Edit|MultiEdit", spec_gate)` on the
Production arms, whose default strictness is `block`,
for every AC-001 arm (all at default strictness), and `.codex/hooks.json` names neither
`permission_gate` nor `span-end`.

### AC-004: Upgrading a pristine 0.67 render retires its files and hook entries

Given a project rendered by 0.67 (built in the test from the fixture's file list via the same
manifest the 0.67 render wrote) plus a user `Stop` hook and one user-edited retired file, when
HEAD's `make --update` runs, then every pristine `RETIRED_PATHS` file is gone, the edited one is
kept, the shipped `permission_gate` entries are gone from `settings.json` and
`.codex/hooks.json`, `span-end` remains only under `settings.json`'s `Stop`, and the user's `Stop` hook remains.

### AC-005: Retired hook entry points are silent exit-0 stubs

`python -m harness_maker.gates.permission_gate` with and without `--subordinate-to-deny-dangerous`,
`python -m harness_maker.hooks.autopilot_autoarm` and
`python -m harness_maker.hooks.loop_gate --mode stop-hook`, each fed a PreToolUse/Stop JSON payload on
stdin from an empty project, exit 0, print nothing to stdout, and create no file in the project.

### AC-006: Removed modules are gone from the dispatcher and the package

For each module named in IRR-001, `hm <module> --help` exits non-zero and
`importlib.util.find_spec("harness_maker.<module>")` is `None`.

### AC-007: Removed make options and CLI subcommands are rejected

`harness-maker make <dir> --autoloop <opt> x` exits 2 for each make option named in IRR-001,
`harness-maker <sub> --help` exits 2 for `health`, `security-scan`, `configure-second-brain`
and `autopilot`, and `hm check --mutation` exits 2.

### AC-008: An old harness.yaml loads and its retired keys warn once, inert

Rule: a retired key warns when its value differs from the schema default (the template always
renders some of them, so presence alone cannot be the trigger). `inert_keys.inert_key_warnings`
returns exactly one line each for a data dict setting `second_opinion.models: [codex]`,
`second_brain.enabled: true`, `ref_folders: [docs]`, `sibling_repos: [../x]`,
and `interview.deep_gate.eig_epsilon: 0.9` (and none for `autonomy.level: auto_full`, which stays live), and `[]` for the
`harness.yaml` HEAD renders for Side and for Production.

### AC-009: hm check reports no security, CVE or mutation section

`hm check --json` (with and without `--harness`) on a fixture project returns sections whose
names are a subset of `{approval, gates, ac, review, contract, harness}` and contains none of
`security`, `cve`, `mutation`; `approval`, `gates` and `ac` are present.

### AC-010: Maker routes without research or goals

The rendered Maker (Claude and Codex) contains neither `research` nor `intent-layer`, contains the
line `Otherwise unclear → spec`, still names `project-knowledge/SKILL.md`, and is at most 4,689
characters.

### AC-011: The digest has no autopilot or intents key

`hm world_model digest` on a fixture project exits 0 and its JSON has neither an `autopilot` nor
an `intents` key. `world_model_digest.next_stage` returns `spec` for a task with no artifact and
for a task with only `RESEARCH-<slug>.md`, `execute` after an approved SPEC, and `wrapup` after a
REVIEW (the last two as today).

### AC-012: make --update keeps retired values in harness.yaml

Given a project whose `.claude/harness.yaml` sets `second_opinion.models: [codex]`,
`second_brain.enabled: true` (with a vault path) and `ref_folders: [docs]`, when HEAD's
`make --update` runs, it exits 0 and the re-rendered `harness.yaml` parses to those same values.

## Verification

| Scenario | Mode | AC |
|---|---|---|
| S1 | unit (render) | AC-001, AC-002, AC-010 |
| S2 | unit (render) | AC-003 |
| S3 | integration (make over a tmp project) | AC-004 |
| S4 | integration (subprocess) | AC-005 |
| S5 | unit + integration | AC-008, AC-012 |
| S6 | integration (subprocess) | AC-006, AC-007 |
| — | integration | AC-009, AC-011 |

## Open Questions

None.

## Refinement Decisions

- **One SPEC, one PR.** All groups ship together so the DRI approves and merges once. Undo: revert
  the one squash commit.
- **Keys stay in the schema (IRR-002).** Same pattern as 0.64.0 (`inert_keys`); deleting keys would
  make a 0.67 `harness.yaml` fail under `extra="forbid"`. Cost to undo later: none.
- **Rubric templates stay in the package.** This repo's own judgment ACs resolve `rubric_id` from
  `templates/rubrics/`; only rendering into user projects stops.
- **G6 dev-only means unwired, not moved.** The analyzers stay in the package so `scripts/` and
  benches keep importing them; moving files would churn imports for no gain.
- **`light_lane` stays.** It is not dead: `hm check`'s no-CI fallback reads `lane_of`.
- **`resolve_base_root`, `_git_stdout` and `resolve_marker_root`** move to a small shared module
  before their owners are deleted; behaviour unchanged.
- **The bench's `hm intent metric record` option** is dropped from `scripts/bench_light_lane.py`.
- **Call sites in kept code** (spec-validator round): `worktree.py` cleanup stops calling
  `autopilot.gc_expired_markers` and simply unlinks any leftover `.claude/.hm-autopilot*` file;
  the rendered `.gitignore` keeps that glob so a leftover marker is never staged. `wrapup_receipt`
  and `readiness` drop their Second Brain reads; `world_model_digest` drops its `intent_cli` and
  `autopilot` reads; `freeze`, `spec_machine`, `review_effect`, `review_churn`, `spec_need` and
  `stage_agent_ledger` import `resolve_base_root` from the new shared module.
- **`next_stage` starts at spec.** With `/hm:research` gone a task with no artifact (or only a
  hand-written RESEARCH doc) goes to spec; `parked` keeps its current rule.
- **`spec_gate` stays.** It is part of SDD (strictness `block`), not of a retired group.
- **Stop's `span-end` stays (execute amendment, 2026-12-02).** Found while implementing: Maker's
  digest marks a task `interrupted` only when the span log holds `end` rows, and only the Stop
  hook writes them. Removing it would silently turn off the resume fix (SPEC-maker-resume-no-ask,
  saga S4r 0/5 → 5/5), which is cross-session memory, not observability. PreCompact's `span-end`
  (timing only) still goes. AC-002, AC-003, AC-004 and AC-005 were narrowed to match.
- **`autonomy.level` stays live, and so does `--autonomy-level` (execute amendment, 2026-12-02).**
  Found while implementing: `hm check`'s approval section lets an unstamped SPEC pass only at
  `auto_full`, and the bench (`scripts/bench_light_lane.py`, `scripts/saga_bench.py`) renders
  with `--autonomy-level auto_full` to run unattended. Making it inert would fail every bench
  run at the approval gate, and dropping the flag would change the bench's runner hash. Only
  `autonomy.autopilot_persistent`/`pipeline`/`step_cap`/`time_cap_min` stay inert (as since
  0.64.0), and `--autonomy-persistent` goes. IRR-001, IRR-002, S5 and AC-008 were narrowed.
