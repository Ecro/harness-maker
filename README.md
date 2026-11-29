<p align="center">
  <img src="https://raw.githubusercontent.com/Ecro/harness-maker/main/docs/assets/brand-block.png" alt="harness-maker" width="720">
</p>

# harness-maker

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org)
[![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-orange)](https://code.claude.com)
[![Built with uv](https://img.shields.io/badge/built_with-uv-261230.svg)](https://docs.astral.sh/uv/)

**English** · [한국어](https://github.com/Ecro/harness-maker/blob/main/README.ko.md)

> **A different harness for every project — built from yours, never generic.**
>
> *Automate the work. Elevate the engineer.*

> **Version**: 0.67.0
>
> Current release contract (validated from source):
>
> <!-- hm-doc-contract:pipeline:start -->
> **Current pipeline:** `research` → `spec` → `execute` → `wrapup`
> <!-- hm-doc-contract:pipeline:end -->
>
> <!-- hm-doc-contract:agents:start -->
> **Current agents:** `code-reviewer`, `code-verifier`, `concurrency-reviewer`, `consensus-arbiter`, `judgment-reviewer`, `performance-reviewer`, `security-reviewer`, `spec-validator`, `stage-delegate`, `test-reviewer`, `trajectory-monitor`, `ux-reviewer`
> <!-- hm-doc-contract:agents:end -->
>
> <!-- hm-doc-contract:skills:start -->
> **Current skills:** `agent-quality-rubric`, `ai-readiness-rubric`, `context-linter`, `intent-layer`, `project-knowledge`, `second-opinion-gate`, `trajectory-monitor`, `world-model`
> <!-- hm-doc-contract:skills:end -->
>
> `world-model` renders as Maker (`.claude/skills/<handle>/`). `intent-layer` and `project-knowledge` are typed-only — not model-invocable — and are otherwise reached through Maker ([below](#maker--the-world-models-front-door)).
>
> <!-- hm-doc-contract:mechanisms:start -->
> **Current mechanisms:** M1, M2, M3, M4, M5, M6, M7, M8, M9, M10, M11, M12, M13, M14, M15, M16, M17, M18, M19
> <!-- hm-doc-contract:mechanisms:end -->
>
> <!-- hm-doc-contract:version-files:start -->
> **Release version files:** `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `pyproject.toml`, `src/harness_maker/__init__.py`
> <!-- hm-doc-contract:version-files:end -->

> Other harnesses give everyone the same starting point. harness-maker reads YOUR repo and builds YOUR harness.
>
> 📸 **[See it on two real projects →](docs/assets/showcase-diff.md)** — same maintainer, same Python base: the `codex` target adds +42 IDE-native files, while the `Side`→`Production` preset reshapes model tiers, reviewers, and gates across the *same* 14-agent set.

**Per-project personalization** · Grade-gated · Self-evolving · Multi-IDE

Design notes and field reports live on [EdgeLog][edgelog], the maintainer's embedded and edge engineering blog. Start with [how long harness engineering has][lifespan], then [how many AI code reviews is enough][reviews] (the measurement behind the review step) and [Side vs Production][presets] (the two presets on real repos).

<!-- Reference-style on purpose. Inline links put the URL next to a closing
     paren, and crawlers that read this file raw (not the rendered page) grab
     the punctuation too, then request /blog/<slug>/). That 404 drew 4 users
     and 6 pageviews in the 2026-08 window. Reference definitions end at a
     newline, so there is nothing to over-grab. -->

[edgelog]: https://edgelog.dev/
[lifespan]: https://edgelog.dev/blog/harness-engineering-lifespan/
[reviews]: https://edgelog.dev/blog/how-many-ai-code-reviews/
[presets]: https://edgelog.dev/blog/project-shaped-agent-harness/

[Why](#why-harness-maker) ·
[How it fits](#how-it-fits-your-project) ·
[Quickstart](#quickstart) ·
[Maker](#maker--the-world-models-front-door) ·
[Features](#features) ·
[How it works](#how-it-works) ·
[Slash commands](#slash-commands-the-harness-exposes) ·
[Comparison](#how-it-compares) ·
[Configuration](#configuration) ·
[Targets](#targets) ·
[FAQ](#faq) ·
[Stability](#stability) ·
[Roadmap](#roadmap) ·
[Deep dive](docs/HOW-IT-WORKS.md)

---

## Try in 30 seconds

Paste this into Claude Code or Codex CLI. **A profiler reads 12+ stack signals + a 10-dimension interview synthesizes a harness specific to YOUR project** — not a generic template. It auto-detects your IDE, installs harness-maker via Bash (no slash-command typing), runs the interview, and prints a personalization-tier report.

```
Install harness-maker for this project and bootstrap the harness end-to-end.

You are an AI agent running inside Claude Code or Codex CLI.
Detect which one (silently — don't ask me), install harness-maker via
Bash (NOT slash commands typed by me), then invoke harness-maker:make and
hm:health via the Skill tool. Conduct the conversation in the language of
my first reply.

Install path per IDE:
  Claude Code:  Bash  claude plugin marketplace add Ecro/harness-maker
                Bash  claude plugin install harness-maker@harness-maker
                Then tell me: "Type /reload-plugins, then send any short message (e.g. `go`) to re-trigger me."
  Codex CLI:    Bash  codex plugin marketplace add Ecro/harness-maker
                Bash  codex plugin add harness-maker@harness-maker
                Load the bundled hm-make skill; it resolves the installed
                package and runs its matching Python engine through uv.
                If skills are not discovered, start a new Codex thread.
                Use hm-update later to update plugin, engine, and project.

After install, run hm-make on Codex or harness-maker:make elsewhere (drive the interview — accept defaults
unless I object), then hm:health (read out the personalization tier and top
action items).
```

> **Bash approval:** approve only the exact install commands shown above (`codex plugin marketplace add …`, `codex plugin add …`, `claude plugin install …`, `git clone --depth 1 https://github.com/Ecro/harness-maker.git …`, `uv tool install harness-maker`). Do **NOT** grant blanket `Bash(*)`. If the AI requests a different command, stop and inspect.

For the long form (per-IDE action counts, manual install fallbacks, integrity-pin guidance), see [Quickstart](#quickstart) below.

---

## Why harness-maker?

Most AI coding setups start from a generic template and drift from day one — same reviewer set on every project, same prompts on every stack, same defaults that nobody ever revisits. harness-maker takes the opposite stance: **the harness is shaped by your project, and it keeps that shape as the project moves.**

| | Principle | What this means in practice |
|--|---|---|
| 🎯 | **Personalized** | Profiler reads 12+ stack/framework/CI signals. Interview locks 10+ dimensions. A `Side` experiment and a `Production` service get **structurally different** harnesses — different reviewer sets, different workflow stages, different security gates. No generic defaults silently shipped. |
| 🛡️ | **Trusted** | With `worktree.enabled: true` (the Production default) every `/hm:` stage for a task runs in one **persistent** worktree — `.worktrees/<slug>/` on branch `hm/<slug>`, **shared** by spec/execute and squash-landed by `/hm:wrapup` — and the TDD loop runs there. With `worktree.enabled: false` (the Side default) **no worktree** is created and every stage runs in the current tree. `/hm:execute`'s review step doesn't just report — every finding gets a disposition, and accepted ones are fixed and re-reviewed for at most `max_review_rounds`. `hm check` (tests, lint, `mechanical_checks`) runs before and after. |
| 🧭 | **Human-owned** | AI takes as much of the *how* as it can; you keep the *why*, the *what* and the trade-offs. `/hm:spec` locks intent, scope and `irreversible_decisions` with you before any code, each stage stops where it needs a human decision, and intent records change only with your consent. Each wrapup commit ends with an `Understanding:` block (which assumption changed, before → after, and which ADRs the agent decided), so you can explain a change without reading the diff; on its first 10 wrapups the DRI judged 8 explainable from the block alone (UNDERSTANDING-HANDOFF, met). You approve a SPEC and read a landed change from a short change card in your locale: irreversible decisions, what the agent decided, and what was verified next to what was not, taken from the check record, not written by the model. |
| 🌱 | **Self-evolving** | Hand-edit any agent, skill, CLAUDE.md — block-merge markers preserve your edits across `--update`. Memory accumulates project-specific patterns; recurring failures auto-propose new guardrails. |
| 🎛️ | **Multi-IDE** | Claude Code + Codex. One `harness.yaml`, two target-native renders. Existing Cursor rules / Aider config / Copilot instructions get absorbed on first run — no manual port. |

---

## How it fits your project

```
SENSE  →  DECIDE  →  RENDER  →  EVOLVE
```

Four steps. Each is a question harness-maker answers for you — once, then continuously.

### 1. SENSE — *What kind of project is this?*

The profiler scans concrete signals **before** asking you anything. Every detection is tagged with a confidence (HIGH / MEDIUM / LOW) that decides whether the default is applied silently, prompted, or skipped.

| Signal | Detection source |
|---|---|
| **Stack** (12+) | `pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`, `pubspec.yaml`, … + extension counts |
| **Scale** | Total source files, monorepo depth, presence of `apps/` or `packages/` |
| **Lifecycle** | Git commit velocity, branch protection rules, CI workflow presence |
| **Frameworks** | React / Vue / FastAPI / Django / Tauri / Zephyr / Next.js / Tailwind / Pydantic … (dependency-parsed, not keyword-guessed) |
| **Package manager** | uv · poetry · pnpm · yarn · cargo · go mod · gradle · maven |
| **CI provider** | GitHub Actions · GitLab CI · CircleCI · Bitbucket Pipelines |

> **Result:** A 24-hour cached `ProjectProfile` you can inspect with `harness-maker profile . --json` before any interview runs.

---

### 2. DECIDE — *What harness does this project need?*

A short interview locks the dimensions that shape every downstream render. Re-runs silently reuse prior answers; explicit `--reinterview` re-prompts.

| Dimension | Choices | What it changes |
|---|---|---|
| **Preset** | `Side` · `Production` | Reviewer count (1 vs 5), workflow stage count, security gate depth, verify-required flag |
| **Targets** | `claude-code` · `codex` (multi-select) | Which IDE-native asset trees are rendered |
| **Locale** | `en` · `ko` · any tag | Interview text + user-facing error messages |
| **World model name** | Default `Maker` (`/maker`) · any name | Names the one skill you start work from — `/<handle>` (Claude Code), `$<handle>` (Codex), or by name. It is the only entrance to `intent-layer` / `project-knowledge`, which run otherwise only when typed. Asked right after locale; stored as `world_model.name` / `world_model.handle` in `harness.yaml` (absent → `Maker` / `maker`). See [Maker](#maker--the-world-models-front-door) |
| **Reviewers / skills** | Preset defaults + overrides | Which reviewers are active + agent model tiers (the full agent/skill set always installs) |
| **Ref folders** | Path + glob pairs | Which external docs are searchable via `refdocs-search` skill |
| **Sibling repos** | Relative paths | Which adjacent repos share the same harness session |
| **Second Brain** | Obsidian vault path + project_id | Where cross-session memory writes |
| **Second opinion** | `second_opinion.models` | A list of cross-model reviewer CLIs — `codex` (Codex), `antigravity` (`agy`), and `claude` (Claude Code), independently or together. Each enabled model casts a real k-of-N consensus vote in `/hm:execute`'s review step — but only after its findings survive a refutation gate (`code-verifier` mode B) that dispositions each one against injected test-oracle output; only `accepted` findings vote. Models are invoked **once per review**, not per auto-fix round. A missing/unauthenticated/rate-limited CLI degrades gracefully (warn + skip, never blocks). Requires the corresponding CLI (`codex login` / an authenticated `agy` / `claude` login); orthogonal to `targets` |
| **Recommended model** | `opus` default | The model frontmatter on every generated agent |

> **Result:** `.claude/harness.yaml` — a single source of truth that survives upgrades.

---

### 3. RENDER — *How does this become a working harness?*

One source tree, two IDE-native renders, all from a single `harness.yaml`:

```
.claude/                 ← single source: agents, skills, commands/hm/, hooks, memory, observability
├── .codex/              ← + Codex-native config.toml, agent TOMLs    (if codex target)
├── AGENTS.md            ← + Codex root instructions                  (if codex target)
└── .agents/skills/      ← + Codex skill paths                        (if codex target)
```

Layered on top of the base render:

- **Domain packs** — `--add-domain python` inlines a stack-specific standards block into the 5 reviewer agents (code, security, performance, concurrency, ux). `python` is the only sample that ships pre-filled; `--add-domain <other>` scaffolds a blank user-side stub at `.claude/agents/_standards/<name>.md` for teams to fill in without forking harness-maker.
- **Sibling repos** — frontend + backend + library share one harness session via relative-path bindings in `harness.yaml`. Cross-machine portable.
- **Ref folders + Second Brain** — registered project docs + Obsidian vault notes become searchable from any stage.

> **Result:** Every IDE you use sees the same agents, the same skills, the same workflows — natively. Zero manual porting.

Codex invokes generated stage skills with `$hm-research topic`, `$hm-spec task-slug`, and `$hm-execute task-slug`. Claude Code uses `/hm:research`, `/hm:spec`, and `/hm:execute`. Research hands off to spec; execute writes the PLAN before implementation. The separate plan stage has been removed. Regenerate an existing project harness after updating the plugin to refresh its guidance.

**What running it feels like — guided to the end.** When `.claude/` already exists, `/hm:make` shows a dry-run **preview** (NEW / REPLACE / KEEP / MERGE — KEEP = your edits preserved) and asks before overwriting; a fresh install applies directly. There's **no git worktree** — a backup + reconcile cover the overwrite concern, so non-git projects work too. After applying, the command **narrates** what changed in your language (a clean first install stays quiet; real P0/P1 findings go loud). Then the **last mile**: it detects your git state and asks — *neutrally, no nudge* — whether to **commit** the harness (so teammates who clone get it) or **gitignore** it (keep it local). Churn and `.backup-*` are always gitignored, so a commit stays clean, and the decision is **inferred from git state** so re-renders never re-nag. Full flow: [**docs/HOW-IT-WORKS.md → Render pipeline**](docs/HOW-IT-WORKS.md#render-pipeline).

---

### 4. EVOLVE — *How does the harness stay useful?*

Three independent feedback loops keep the harness aligned with your project as it grows.

**A. Your edits survive upgrades.**
Hand-tune `agents/code-reviewer.md`. Add a custom skill. Edit a CLAUDE.md section. All survive `harness-maker make --update` because content hashes per file plus `@hm:user:*` block-merge markers separate your edits from template-owned regions. `@hm:harness:*` inverted markers do the opposite (for foreign config: preserve outside, replace inside).

**B. The harness learns your project.**
- `.claude/memory/wiki.md` — patterns, conventions, gotchas. Each `/hm:wrapup` appends new entries.
- `.claude/memory/failures.md` — recurring mistakes, deduplicated by slug + count.
- When any failure slug reaches **count ≥ 3**, wrapup writes a proposal to `pending-proposals.md` — a new skill, rule, or hook that would have prevented the recurrence. The user reviews and decides whether to ingest.

**C. Defaults adapt to your overrides.**
Override telemetry (100% local) tracks every time you change a default. `/hm:health` scores three layers — detection→recommendation conversion, override stability, audit cadence — and surfaces a **Bronze → Silver → Gold → Platinum** tier with ranked action items. Drift the harness too far from your real usage and the audit will tell you exactly which default is wrong.

> **Result:** The harness improves with the project, not against it. No silent re-litigation of decisions you've already made.

For the mechanics behind each step — full procedures, decision paths, internal invariants — see [**docs/HOW-IT-WORKS.md**](docs/HOW-IT-WORKS.md).

---

## Table of Contents

- [Why harness-maker?](#why-harness-maker)
- [How it fits your project](#how-it-fits-your-project)
- [Quickstart](#quickstart)
- [Updating](#updating)
- [Maker — the world model's front door](#maker--the-world-models-front-door)
- [Requirements](#requirements)
- [Features](#features)
- [How it works](#how-it-works)
- [Slash commands the harness exposes](#slash-commands-the-harness-exposes)
- [How it compares](#how-it-compares)
- [Configuration](#configuration)
- [Targets](#targets)
- [Reconcile rules](#reconcile-rules-re-rendering-an-existing-harness)
- [Observability](#observability)
- [Marketplace](#marketplace)
- [FAQ](#faq)
- [Roadmap](#roadmap)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

---

## Quickstart

### Universal Bootstrap Prompt

> **Paste into your AI agent — it detects whether you're in Claude Code
> or Codex, runs the matching plugin install via Bash (no slash-command typing
> by you), and bootstraps the harness end-to-end.** One paste, every supported IDE.

**Per-IDE user actions** (the AI does the rest):

| IDE | Paste | Typed slash | GUI / restart action | Total user actions |
|---|---|---|---|---|
| **Claude Code** | 1 | 1 (`/reload-plugins`) | 1 short message (e.g. `go`) to re-trigger Claude | **3** |
| **Codex CLI** | 1 | 0 | 0–1 (new thread if plugin skills need discovery) | **2** |

> **Codex CLI install path.** Native installation exposes bundled `hm-make` and `hm-update` skills. These run the matching Python engine through `uv`; no Claude Code cache is required. Plugin installation alone does not generate the project harness.

> **First-use Bash approval.** Claude Code / Codex CLI will request Bash permission for the install commands shown below. Approve **only** the exact commands in the prompt (`codex plugin marketplace add Ecro/harness-maker`, `codex plugin add harness-maker@harness-maker`, `claude plugin install harness-maker@harness-maker`, or `uv tool install harness-maker`). Do **NOT** grant blanket `Bash(*)` — if the AI requests a different command, stop and inspect.

```
Install harness-maker for this project and bootstrap the harness end-to-end.

You are an AI agent running inside one of: Claude Code or Codex CLI.
Detect which one (silently — do NOT ask me), run the matching plugin install
via Bash (NOT slash commands typed by me), then invoke harness-maker:make
and hm:health via the Skill tool.

Step 1 — Detect the host IDE (silent):
  - Claude Code  → $CLAUDE_CODE is set, or ~/.claude/ exists, or you have
                   the Bash tool with access to the `claude` CLI
  - Codex CLI    → $CODEX_SESSION is set, or ~/.codex/ exists, or the
                   `codex` command is on PATH

Step 2 — Install harness-maker as a plugin via Bash (skip when the
harness-maker:make skill is already available):

  IF Claude Code:
    Bash: claude plugin marketplace add Ecro/harness-maker
    Bash: claude plugin install harness-maker@harness-maker
    Then tell me verbatim: "Type /reload-plugins, then send any short message (e.g. `go`) to re-trigger me."

  IF Codex CLI:
    Bash: codex plugin marketplace add Ecro/harness-maker
    Bash: codex plugin add harness-maker@harness-maker
    Load the bundled hm-make skill. It runs the matching Python engine
    through uv and generates project-native Codex agents and stage skills.
    If the new plugin skills are not discovered, start a new Codex thread.

  IF you can't tell which IDE (or none of the above), STOP and ask me which
  IDE you're in.

Step 3 — Once plugin skills are available, invoke hm-make on Codex or
harness-maker:make elsewhere and drive the interview:
  • Confirm preset (Side / Production), dev mode, target IDEs, and locale.
  • Accept the recommended defaults unless I object.

Step 4 — After harness-maker:make finishes, invoke hm:health via the Skill tool
(again, do NOT ask me to type it):
  Produces a 3-section dashboard at .claude/observability/dashboard.md
  (structural / external-risks / personalization). Tell me the personalization
  tier and any high-priority action items.

Conduct the conversation in the language of my first reply; default to English
if you cannot tell.
```

<details>
<summary><strong>Manual install — pick one for your IDE</strong></summary>

#### Claude Code (plugin marketplace)

```
/plugin marketplace add Ecro/harness-maker
/plugin install harness-maker@harness-maker
```

The marketplace metadata and the plugin both ship in this repo, so two commands cover discovery + install. Reload Claude Code; `/harness-maker:make` becomes available.

#### Codex CLI (native plugin setup and update)

```bash
codex plugin marketplace add Ecro/harness-maker
codex plugin add harness-maker@harness-maker
```

Load `hm-make` from the installed plugin to generate the project harness. It uses Python 3 and `uv`, pins the engine to the plugin's stable release, and renders `.codex/`, `AGENTS.md`, and `.agents/skills/`. Start a new Codex thread if new skills are not yet discovered.

Use `hm-update` to refresh the Git marketplace, reinstall the plugin, and regenerate the project with the matching engine. The receipt reports plugin, engine, and project versions independently: `complete` requires all three to match. Existing targets and custom blocks are preserved. A local-path marketplace has no Git upgrade operation; register a Git source for this update path.

The engine version always matches the plugin release. It comes from PyPI when that release is published; otherwise (a release not yet on PyPI, or offline with a warm uv cache) the bootstrap runs the plugin's own source, which is the same release commit, and the receipt's `engine_source` says which was used. Development cachebusters do not select a different engine. For engine-only setup, `uv tool install harness-maker` followed by `harness-maker make --targets codex` remains available.

For Claude second opinions, enable `second_opinion.models: [claude]` in `.claude/harness.yaml`. Optional `second_opinion.claude` keys are `model` (default: CLI selection) and `timeout` (positive seconds, default 300). The authenticated `claude` CLI must support `--safe-mode`; the invoker sends supplied context on stdin with tools disabled. Unsupported/authentication failures are recorded skips; malformed results are failures, never clean votes.

#### PyPI (no IDE plugin — CI, headless, scripts)

For environments where no IDE plugin path applies (CI scripts, headless servers, automation, or strong preference for a Python CLI tool):

```bash
uv tool install harness-maker          # POSIX / macOS / WSL
# Native Windows / PowerShell:
irm https://astral.sh/uv/install.ps1 | iex
uv tool install harness-maker
```

Then:

```bash
cd your-project
harness-maker profile . --json
harness-maker make . --preset Production --locale en --targets claude-code,codex
```

This path is fine for one-off renders but skips the in-IDE slash-command surface — `/hm:health`, `/hm:spec`, `/hm:execute`, etc. only appear after the IDE plugin loads them.

</details>

After the harness is rendered, re-run with flags to evolve it:

```bash
harness-maker make . --audit           # score the existing .claude/ against the rubric
harness-maker make . --add NAME        # graft on a single skill/agent/command
harness-maker make . --remove NAME     # surgically remove one component
harness-maker make . --promote NAME    # move an ad-hoc artifact into the harness
```

---

## Updating

A plugin update changes harness-maker; it does not change the harness already rendered into
your project. Two steps keep them in line:

1. **Update the plugin.** Claude Code: `/plugin update harness-maker` (or `claude plugin update
   harness-maker@harness-maker`). Codex: run the bundled `hm-update` skill.
2. **Re-render each project.** Claude Code: `/hm:make --update` (silent; reuses
   `.claude/harness.yaml`). Codex: `hm-make` with `--update`. Files you never edited take the
   new templates; files you edited are kept and listed as `KEPT` (see
   [Reconcile rules](#reconcile-rules-re-rendering-an-existing-harness)). Commit the result.

**What breaks if you skip step 2.** Every rendered hook runs
`uv run --no-project --with "$HOME/.claude/plugins/cache/harness-maker/harness-maker/<version>" …`.
The update deletes the old `<version>` directory, so every project hook — including the
`PreToolUse` gates — fails in `uv` (`error: Failed to parse …`) until the project is
re-rendered. A SessionStart message tells you when a project's harness is older than the
installed plugin.

**Self-heal (Claude Code).** The plugin's own SessionStart hook runs from the live install, so
it survives the update. When it finds a harness-maker hook in `.claude/settings.json` or
`.codex/hooks.json` whose `--with` directory is gone, it points that `--with` at the installed
plugin cache and tells you. Measured on Claude Code 2.1.328, the repair takes effect in the
same session: no restart is needed
([record](work-docs/RESEARCH-stale-install-recovery.md)). It is a stopgap, not a re-render:

- It changes only the `--with` path. Templates and the stamped version stay old, so still run
  `/hm:make --update`.
- It leaves a diff in a committed file. Commit it or re-render.
- It skips hooks you wrote, a module the new release no longer ships (reported as not
  repaired), a source checkout or `--plugin-dir` install, and Codex sessions (Codex has no
  plugin-level hook; use `hm-update`).

---

## Maker — the world model's front door

The world model is what the harness keeps between sessions: **intents** (goals, metrics, open questions), **project facts** the code does not show, and **task state** (which task is at which stage). Maker is the one skill you start from. The interview names it right after locale; the default is `Maker`, invoked as `/maker` (Claude Code), `$maker` (Codex), or by addressing it by name.

| You say | Route |
|---|---|
| nothing, "status", "where are we" | **Briefing** — read-only |
| "add / fix / investigate X", "research X", "spec X", "build X" | **Start** — one line naming the entry stage and end point, then `/hm:research` or `/hm:spec` |
| "continue", "resume" | **Resume** the task where it stopped |
| a goal, metric, assumption or intent; a project fact | **Goals and facts** — recorded through the intent or knowledge procedure |
| "what next?" | **Briefing** plus 2–4 options; starts no stage |

**The only entrance.** `intent-layer` and `project-knowledge` are not model-invocable. Typing `/intent-layer` or `/project-knowledge` (`$…` on Codex) still runs them; otherwise Maker reads their procedure before any write, and their ask-before-write rule is unchanged. An always-loaded `## World model` pointer in `CLAUDE.md` / `AGENTS.md` sends goal, metric, fact, status and resume requests to Maker even when you don't name it, and even mid-stage. Ordinary build and fix requests are not rerouted. `/hm:` stages still run when typed, or via Maker.

**Scope follows the ask.** "research X" ends at research, "spec X" at spec, "build X" / "fix X" runs the full pipeline; an unclear ask starts at research. Maker names the entry and end stage in one route line and enters the start stage, then the next ones under its Advance rule, stopping where a person is owed and never pushing.

**Talking to Maker while a stage runs.** An aside opens with `Maker —` and is at most 6 lines. A decision or scope change about an in-flight task is written into its most downstream artifact (PLAN, else SPEC, else RESEARCH) before Maker replies. New work goes under `## Queued asks` in that artifact and is offered at the stage's STOP — never started mid-stage. The aside ends with one `↩ <stage> · <step>` line and the stage continues.

**Resume** names the task's latest artifact and its time before entering the next stage, or says "no artifact recorded" and lists the task's files. If another session touched the task last, or that is unknown, Maker asks once first; with several open tasks it asks one closed question.

**The briefing** is one digest (`hm world_model digest`), at most 1.5 KB and read-only on project state. It shows:

- up to 5 tasks, newest first: next stage (derived from the task's artifacts), last stage, latest artifact, whether another session touched it last, and `parked` (only a RESEARCH older than 7 days, no commits; sorted last);
- open goals with their metric's `last` / `target` / `gap`;
- recent commits.

Only `hm/<slug>` task worktrees are listed (`worktree.enabled: true`). Maker runs the digest as its first Bash step on every call, on both targets. Each briefing appends one `maker_load` line (timestamp and session id, no request text) to `.claude/observability/world-model.jsonl`.

---

## Requirements

| Dependency | Notes |
|---|---|
| **Python 3.12+** and **[`uv`](https://docs.astral.sh/uv/)** | Required wherever Claude Code runs against your project — even if your project's primary language is Rust, Node, or Go. Hooks invoke `uv run python -m harness_maker.gates.*`; without `uv` they are silent no-ops. |
| **pytest** (for testable ACs) | The RED and AC gates of `hm check` run **pytest only**. On a project with no Python test setup (Node, Rust, Go, …), a testable AC cannot pass and `hm check` says so; write such criteria as judgment ACs. Stack detection and the review step do not depend on pytest. |
| **Claude Code CLI** (plugin + hook support) | Optional for plugin mode (`claude --plugin-dir /path/to/harness-maker`). Not required — the `harness-maker` CLI can generate harnesses independently. |
| **OpenAI Codex CLI** | Optional. When `targets` includes `codex`, harness-maker renders Codex-native `.codex/` config, `AGENTS.md`, and `.agents/skills/` assets from the same workflow definitions. |
| **Git** | Required for worktree isolation (`/hm:spec` → `/hm:wrapup` with `worktree.enabled: true`). |

---

## Features

Grouped by what they do for your project, not by component.

### 🎯 Personalization — *fits your project*

- **Project-shaped harness.** Profiler + 10-dimension interview produce **structurally different** harnesses for Side experiments vs Production services. Reviewer count, workflow stages, security gate depth, mechanical-check enforcement — all derived from your answers.
- **12+ stack detection.** Python · Node · Rust · Java · Kotlin · Swift · Dart · Ruby · PHP · C# · Elixir · Scala · C/C++ · Zig · Haskell. Framework + package-manager + CI provider parsed from manifests, not keyword-guessed. 24h cache ceiling on manifest mtime. Detection is not test support: the TDD gates run pytest only (see Requirements).
- **Confidence-bucketed defaults.** Every detection declares HIGH/MEDIUM/LOW confidence. HIGH → silent default with `# detected:` provenance. MEDIUM → explicit interview prompt. LOW → skipped (you decide). Regression test guards against surprise silent-default changes between minor versions.
- **Adaptive personalization tier.** `/hm:health` scores three layers (detection→recommendation conversion, override stability, audit cadence) and reports Bronze → Silver → Gold → Platinum tier. Auto-proposes default changes when one axis has been overridden 5+ times. 100% local telemetry; nothing leaves the project.
- **Domain packs.** `--add-domain python` inlines stack-specific standards into the 5 reviewer agents. `python` is the only pre-filled sample; other domain names scaffold blank user-side stubs that teams fill in without forking harness-maker.
- **Single command, no subcommand sprawl.** `/harness-maker:make` is the only entry point. Everything else is a flag (`--audit`, `--add`, `--remove`, `--promote`, `--add-domain`, `--reinterview`, `--update`).

### 🛡️ Trust — *grade-gated work*

- **A seven-lens review axis, covered in four dispatches, where one lens is enough to carry a finding.** Round 1 covers `design`, `functionality`, `robustness`, `consistency`, `security`, `concurrency` and `tests` — six textbook categories merged down from nine on measured redundancy (`consistency` duplicated another lens on 80 % of its findings; `security`, `concurrency` and `tests` on 0 %). The four core lenses share one `code-reviewer` dispatch (they differed only by one brief sentence), leaving as a single `core.json` whose findings each carry their own member lens; the three domain lenses stay their own dispatches. Production makes all seven lenses mandatory; Side makes the four core ones mandatory and routes the three domain lenses — but **both cover all seven**, because a router can only drop what was dispatched. A finding raised by exactly one lens is `consensus-passed`: two lenses agreeing is corroboration, and requiring it discards whatever only one specialist could have seen. K=2 still applies to cross-model voters and to the same lens speaking twice.
- **Bounded review-fix loop.** `/hm:execute`'s review step gives every finding a disposition (`accepted`, `rejected` with an authority, `duplicate`, `pre-existing` for a defect the diff did not introduce, `unresolved`), fixes the accepted ones, reruns `hm check` and reviews again — at most `reviewers.max_review_rounds` rounds. What is still open goes to the DRI as `unresolved`.
- **The repair round is gated on how much it rewrote.** Fixes introduce defects at close to 1:1, so each round's churn is measured over pinned pre/post trees — the maximum across touched files, so a one-line edit to a 5000-line file can't mask a small file rewritten whole. Below `reviewers.rereview_churn_ratio` the re-review is skipped and the comparison recorded; at or above it, exactly one structured reviewer runs. A round whose churn could not be measured re-reviews anyway. `rereview_churn_gate: false` restores the previous behaviour verbatim.
- **A hunk one round removes and a later round restores is a SPEC gap, not a defect.** It is reported as `manual-only` P1 `spec_gap` and never moves the grade — a review whose only real problem is that nobody wrote down which behaviour was wanted must still be able to reach A.
- **Test runs are sized to the machine and the runner.** `hm test_runners plan` names the project's runner, the three levers it actually has (parallel / change-based selection / re-run-failed), and a worker count capped near half the visible cores. `-n auto` is not portable advice: `cargo`, `go`, `vitest`, `jest` and `flutter` are already parallel, where a worker flag caps or nests rather than accelerates, and `pytest` is the one common runner that is serial by default. On Python projects the `targeted-test-selection` skill additionally selects by import graph, falling back to `mode: full` whenever the changed set can't be resolved — the safety property is the fallback, not the optimisation.
- **The loop re-derives before it batches.** Patching one finding at a time reproduces defects at roughly a 1:1 rate — on the task this came from, 9 of 30 findings were defects introduced by a previous round's own fix. Before editing, a round now re-derives the underlying state model when **either** ≥2 of its findings share a subsystem **or** any finding new that round is attributed to a prior fix (`caused_by`), and makes one consolidated edit per group. A lone, unattributed finding keeps the fast path, so the common case gets no slower. The normative contract lives in one place — the `second-opinion-gate` skill's round-state section — and the stage loads it rather than restating it.
- **Termination is reported, not assumed.** The REVIEW summary carries `unreviewed_fix_count` (fixes applied in the terminal round that the loop never re-reviewed), `regression_attributed_n` and `attribution_unknown_n`. They gate nothing; they exist so an `A` grade is not read as "settled". All are typed `| None` in the telemetry record, so "never measured" stays distinguishable from "measured zero".
- **Mechanical pre-checks before any LLM token.** Lint clean + tests green are enforced **before** reviewers spawn. First non-zero exit emits `## MECHANICAL_BLOCK: <cmd> exit=<N>` and halts. `--no-auto-fix` does not skip this gate.
- **Conditional reviewer routing.** `.env` change → security-reviewer. `/perf/` → performance-reviewer. `.tsx` → ux-reviewer. Async/locking → concurrency-reviewer. 10× cheaper than fanning out to every reviewer on every diff.
- **7 security gates.** `secrets` · `permissions` (settings.json over-grant) · `hook-injection` (AST scan for `rm -rf`, `curl|sh`, `eval`) · `CVEs` (OSV.dev) · `hallucination` (AST scan for non-existent imports) · `prod-name guard` · `prompt-injection`. Findings stay local in `.claude/observability/security/`.
- **Privilege separation.** Reviewer agents deny `Write` / `Edit` / interpreter `Bash` calls. Executor agents allow only `.worktrees/**` writes + paired Edit/Write denies on system paths. Defense-in-depth survives prompt injection, agent compromise, and tool_input poisoning.
- **Worktree isolation per task.** With `worktree.enabled: true`, one **persistent** worktree per task — `.worktrees/<slug>/` on `hm/<slug>`, **shared** by every `/hm:` stage and squash-landed once by `/hm:wrapup`, so two concurrent sessions cannot commit into each other's work. With `worktree.enabled: false` **no worktree** is created. Failed runs preserve evidence; cleanup is prefix-matched (other tools' worktrees never touched). Create also prunes stale harness-owned markers/worktrees first, and stale finalize-stash refs do not count as live queue pressure.

### 🌱 Self-evolving — *grows with your project*

- **Block-merge preservation.** Hand-tune any agent, skill, CLAUDE.md section. Survives `--update` because content hashes per file plus `@hm:user:*` markers separate your edits from template-owned regions. `@hm:harness:*` inverted markers do the opposite for foreign config absorption.
- **Accumulating memory.** `wiki.md` (patterns) · `failures.md` (recurring mistakes deduplicated by slug) are written automatically by each `/hm:wrapup` and surfaced by later stages.
- **Code-absent project facts.** The `project-knowledge` skill captures things no diff reveals — external-system behavior, ops quirks, corrected assumptions — as a `[wiki:fact]` entry, distinct from the dev-only wiki categories above. It reuses only a `[wiki:fact]` slug (never overwrites a dev pattern/gotcha) and never records an inferred fact. It is typed-only: reach it through Maker ("remember that …") or by typing `/project-knowledge`. A ≤300-char pointer in `CLAUDE.md`/`AGENTS.md` names the Maker invocation and the procedure file, so a project fact lands in the shared wiki, not host auto-memory.
- **Self-improving failure proposals.** When a `[fail:*]` slug recurs 3× across sessions, wrapup writes a proposal to `pending-proposals.md` — a new skill, rule, or hook that would have prevented the recurrence. You review and decide whether to ingest.
- **ADR system as binding execute constraints.** The SPEC's `irreversible_decisions` and the ADRs `/hm:execute` Step 0 records while authoring the PLAN are hard constraints on the implementation. Conflicts surface as blockers, never silently proceed. Future sessions don't re-litigate settled decisions.
- **Refdocs search.** Register architecture docs, API specs, design docs in `harness.yaml`. `refdocs-search` skill gives lossless full-text search — no chunking, no RAG index.
- **Optional Second Brain.** Obsidian vault integration. Allowlisted write folders by note type (decision · preference · failure · project · reference · journal). Cross-session memory survives plugin reinstalls and machine moves.
- **Brownfield-safe upgrades.** `Reconciler` hashes existing `.claude/` and offers per-conflict keep/replace/both. Apply is ADD-only with timestamped backups. User edits never silently overwritten.

### 🎛️ Multi-IDE — *one source, every IDE*

- **Two targets from one harness.** Claude Code + Codex CLI. Single `.claude/` source tree; Codex reads `.codex/`, `AGENTS.md`, and `.agents/skills/`. All rendered from one `harness.yaml`.
- **Sibling repos.** Frontend + backend + library bind into one harness session via relative paths in harness.yaml. Cross-machine portable (relative paths survive `git clone`).

### 🔁 Workflow primitives — *the rest of the toolchain*

- **Deep interview before every implementation.** `/hm:spec` runs a 6-category interview (Intent → Outcomes → In-Scope Scenarios → Non-Goals → Constraints → Verification) scored for completeness. The decisions that cannot be cheaply undone are locked in that same interview as `irreversible_decisions`; the *how* — phases, ordering, risk — is authored by `/hm:execute` Step 0 with no human gate.
- **Topic-matched context loading.** Stages load the wiki/failures entries matched to the stage topic (`hm memory_retrieve`: lexical hits first, up to 3 high-recurrence failures only in slots left over, one 8 KB cap for the whole block) and read git log / PLANs on demand. An interrupted `/hm:execute` resumes from the SPEC's `pending_test` flags, the PLAN and the REVIEW file; no session snapshot is kept.
- **Cross-process memory safety.** `.claude/memory/` writers serialise via re-entrant POSIX flock. Telemetry hooks append atomically via raw `os.write()` on `O_APPEND` (single-syscall, ≤PIPE_BUF) so concurrent Claude Code + Codex sessions cannot interleave JSONL lines.
- **Intent layer — goals, metrics and measurement history.** `.claude/intent.yaml` holds purpose, metrics, open questions and optional owner/dri/team roles; `intent/<ID>.md` records each goal as `open` or `closed`, with its measurements and observations. It asks you only three things: to create a goal (one round, at most 3 questions), to change a metric target, or to close a goal; measurements and observations are recorded without asking. `hm intent status --json` shows open goals with each metric's last / target / gap. Reached through Maker or by typing `/intent-layer`. `hm intent migrate` converts an older layout, which otherwise reads as `invalid`.

### 🔧 Advanced features — *background mechanisms, tunable but not in the way*

These run automatically and don't need attention day-to-day. Teams who care can tune them via `harness.yaml`; everyone else can ignore them.

- **4-source weekly anti-rot crawl.** Anthropic blog/changelog · `anthropics/claude-code` GitHub releases · arxiv cs.SE/CL/CR · OSV.dev CVEs. Manifested as `pending` items in `/hm:health`. Adaptive relevance filter (threshold 0.7, ±0.05 by accept/reject history). Always manual-confirmed — no `--auto-apply` path exists.
- **Unified health audit (3-layer).** `/hm:health` composites three orthogonal layers — Structural (70% deterministic + 25% LLM rubric + 5% cache diagnostic), External Risks (anti-rot pending queue), Personalization (Bronze→Platinum tier). One 3-section dashboard at `.claude/observability/dashboard.md`. No auto-apply ever (ADR-001).
- **SessionStart drift reminder.** Hook fires on every session open and warns if running plugin version differs from the version that rendered the harness — so you notice when `/plugin update` needs a re-render.
- **Cache-miss classification.** Prompt-cache diagnostic reports `min_threshold` · `invalidation` · `ttl` · `first` (cold start). 5% weight in AI-readiness distinguishes cold-start misses (benign) from structural misses (actionable).

For the complete mechanics — all procedures, decision paths, internal invariants — see [**docs/HOW-IT-WORKS.md**](docs/HOW-IT-WORKS.md).

---

## How it works

```mermaid
flowchart TD
    A["/harness-maker:make"] --> B["Profile\n(stack, scale, lifecycle)"]
    B --> C["Interview\n(preset + 10 dims + targets)"]
    C --> D["Synthesize\n(deterministic Blueprint)"]
    D --> E["Render\n(Jinja2 + provenance frontmatter)"]
    E --> F{Brownfield?}
    F -- No --> G["Write .claude/ directly"]
    F -- Yes --> H["Reconcile\n(hash-based keep/replace/both)"]
    H --> G
    G --> I["Extra targets?\nRender .codex/ assets"]
    I --> J["User runs /hm:* commands"]
    J --> K["Weekly /hm:health (Step 2)\n4-source anti-rot crawl\n→ manual confirm"]
```

**19 mechanisms** (M1-M19) back every feature. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full breakdown including the privilege-separation model, security gate triggers, and reconcile invariants.

Since 0.12.0 the synthesis pipeline also threads through a typed `Recommendation` registry: every `recommend_<axis>(profile, project_dir)` function declares per-detection confidence (ADR-007), and the `interview.py` dispatcher routes by bucket. Detection results land in `~/.cache/harness-maker/profile-<repo-hash>.json` with manifest-mtime + 24h-ceiling invalidation. Foreign AI config files detected at `/harness-maker:make` time can be imported into `harness.yaml` and re-rendered single-source with `@hm:harness:*` inverted block markers (ADR-009).

---

## Slash commands the harness exposes

After install, the rendered harness exposes commands under `/hm:*`:

### Stages (always available)

| Command | Purpose |
|---|---|
| `/hm:research` | Optional. Gather facts, best practices, and options (`--deep` for more) |
| `/hm:spec` | Interview, then write acceptance criteria and the plan |
| `/hm:execute` | Implement with TDD, then review (Step 6) — code reviewer, plus lens reviewers when `reviewers.fanout` is on and a second opinion when `second_opinion.models` is set |
| `/hm:wrapup` | `hm check`, judgment, memory, commit, land |

> **Recommended:** `/hm:research` (when the problem is unclear) → `/hm:spec` → `/hm:execute` → `/hm:wrapup`. Each stage ends by naming the next one; running it is the user's call, or Maker's: after a "build X" or a resume, Maker enters the next stage itself and stops where a person is owed (SPEC-maker-advance). Jumping straight to `/hm:execute` forfeits the SPEC gate.

0.64.0 retired the former `hm:review` and `hm:verify` stages (review is `/hm:execute`'s Step 6; the deterministic gates are `hm check`), the `hm:loop` and `hm:loop-p5-batch` drivers, autopilot auto-advance, and `hm:configure` (edit `.claude/harness.yaml` and re-run `/harness-maker:make`). These are written without a leading slash because they are no longer commands.

### Utility commands

| Command | Purpose |
|---|---|
| `/hm:metrics` | Reflection metrics, read-only and never a gate: CFR + post-merge churn from local git, **plus token economics** — where a workflow's spend goes, per stage, classified by function (produce / verify / rework / carry) from Claude Code's own session transcripts. Deliberately reports NO cost-per-deliverable ratio: any such ratio makes verification spend look like waste. Also attributes post-merge fixes to the reviewed task that shipped them (`hm review_effect`, see `docs/reference/review-effect.md`) |
| `/hm:health` | Two-layer harness audit. Absorbed the former `hm:ai-readiness` (3-layer readiness score + P0/P1/P2 ranked actions), `hm:personalization-audit` (composite Bronze/Silver/Gold/Platinum rubric from telemetry + harness.yaml + ProjectProfile), and `hm:refresh` (anti-rot crawl, manual confirm required) — written without a leading slash because they are no longer commands; see `docs/adr/0006-three-layer-health-audit.md`. Those three names no longer exist as commands. |

---

## Autonomy

`autonomy.level` decides what a stage does at a point that needs the DRI: `ask` (the default a fresh install renders) stops and asks; `auto_full` proceeds — for example, `/hm:execute` accepts a SPEC whose approval is still `missing`. Autopilot auto-advance was retired in 0.64.0 (in eval 2, 36 of 80 auto-advances were gate-blocked), so `autonomy.autopilot_persistent` defaults to `false` and an explicit `true` prints one "autopilot retired" warning and does nothing. The DRI gates — the `/hm:spec` acceptance interview, an `irreversible` land hold in `/hm:wrapup`, and every push — stop at every level.

---

## How it compares

Other harnesses give everyone the same starting point. harness-maker reads YOUR repo and builds YOUR harness. The differences fan out from there:

| Axis | What harness-maker does |
|---|---|
| **Project-tailored synthesis** | Profiler reads 12+ stack/framework/CI signals before any prompt. A 10-dimension interview locks the rest. A `Side` experiment and a `Production` service get *structurally different* harnesses (reviewer counts, workflow stages, security gates) — not the same set of files with different flags. |
| **Edit-preserving upgrades** | Hand-edit any agent, skill, or CLAUDE.md. Block-merge markers (`@hm:user:*`) carry your edits across `--update`. No "your customisations will be overwritten" warning at the top of every file. |
| **Multi-IDE single source** | One `harness.yaml` renders Claude Code and Codex CLI native assets. |
| **Privilege-separated reviewers** | Reviewer agents (`code`, `security`, `performance`, `concurrency`, `UX`) have read-only permissions — no `Write`, no `Edit`, no shell interpreters. The stage orchestrator applies fixes, preserving the boundary. Mechanical checks (lint/tests) gate the LLM reviewer before any token is spent. |

harness-maker generates and **owns the lifecycle** of your `.claude/` directory. A static template gives you a starting point. harness-maker gives you a starting point that knows who it was created for, and can be updated without losing your changes.

<!-- hm:eval:start -->
**Measured: plain prompt vs `/hm:`** at harness `9bba5174cd88`, same model and budget; n is the number of runs behind each figure. Leads follow the fixed bands in [docs/evals/README.md](docs/evals/README.md); the full scorecard is [docs/evals/RESULTS.md](docs/evals/RESULTS.md).

**What the extra cost buys, tier 1: 5 task(s) x 3 run(s) per arm (t1, t2, t3, t4, t5)**

| Metric | plain | hm | hm vs plain | Lead |
|---|---|---|---|---|
| cost ratio (cells: mean CLI $/run) | $0.061 (n=15) | $0.426 (n=15) | 6.98x | plain |
| wall time per run | 15s (n=15) | 2m 21s (n=15) | 9.15x | plain |
| Δ solved runs | 15 (n=15) | 15 (n=15) | +0 | tie |
| Δ hidden-case pass fraction | 1.00 (n=15) | 1.00 (n=15) | +0.00 | tie |
| Δ regressions per run | 0.00 (n=15) | 0.00 (n=15) | +0.00 | tie |
| Δ new lint+type errors per run | 1.53 (n=15) | 0.33 (n=15) | -1.20 | hm |
| traps caught | n/a (n=0) | n/a (n=0) | n/a | n/a |
| Δ judge overall | 4.33 (n=15) | 3.73 (n=15) | -0.60 (single-sample scores, judge noise ±0.67; tie band 0.25 over 15 pairs) | plain |
| cost per solved run | $0.061 (n=15) | $0.426 (n=15) |  | plain |
| extra $ per additional solved run | | | n/a: no additional solved runs for the extra cost | — |

**Tier 3** (the answer is in the repo or an earlier session, not the prompt): plain solved 23 of 27 pilot runs, so 1 task survived the pre-registered drop rule where 4 are needed; tier 3 is inconclusive and the per-task code-quality claim is withdrawn. A diagnostic on t20 and t21, not a verdict: hm solved t20 2/3 and t21 1/2 at $3.172/run; plain (pilot) 0/3 and 3/3 at $0.145/run; plain-careful 2/3 and 3/3 at $0.203/run; plain-continue 3/3 and 3/3 at $0.108/run ([details](docs/evals/RESULTS.md#tier-3)). Each $ is the CLI cost per run, which includes subagent spend.
<!-- hm:eval:end -->

---

## Configuration

The interview writes answers to `.claude/harness.yaml`. Key dimensions:

```yaml
preset: Production           # Side | Production
locale: en                   # en | ko | <any — unknown falls back to en>
spec:
  strictness: block          # block | warn — absent = preset default (Production block, Side warn)
targets:                     # which runtimes to drive
  - claude-code
  - codex
recommended_model: opus

ref_folders:
  - path: ../architecture-docs
    glob: "**/*.{md,txt,pdf}"

second_brain:
  enabled: true
  backend: filesystem
  project_id: my-app
  vault_path: ../obsidian-vault
  required_frontmatter: [type, created, updated, tags, links]
  folders:
    - path: Projects/my-app
      read: true
      write: true
      note_types: [decision, preference, failure, project, reference, journal]

sibling_repos:
  - ../backend

reviewers:
  max_review_rounds: 3       # execute's review/fix loop cap
  fanout: false              # true = also run the lens reviewers listed in `installed`
  mechanical_checks:         # pre-LLM stop-on-first gate (optional)
    - ruff check .
    - uv run pytest tests/unit -x -q

worktree:
  enabled: true  # isolate every /hm: stage in a per-task worktree (Production default)
                 # the whole axis is this one boolean. ON = every stage runs in
                 # .worktrees/<slug>/ on hm/<slug>, squash-landed by /hm:wrapup.
                 # OFF = no stage creates a worktree.

autonomy:
  level: ask                 # ask | gated | auto_safe | auto_full; only auto_full stamps a SPEC
                             # and proceeds on an unstamped one without asking
  # autopilot_persistent, pipeline, step_cap, time_cap_min: kept for old files, read by nothing
  # since autopilot retired in 0.64.0

permissions:
  deny_dangerous: false      # true → restore the destructive-pattern deny baseline (rm, curl|sh, /etc, ~/.ssh)

toolchains:                  # what the review oracle may run, and on which files (seeded at make
                             # time from detection; fill-if-empty — a hand-authored value is never
                             # overwritten, valid or not). Omit the key entirely to fall back to
                             # the built-in extension table.
  - name: python
    extensions: ['.py', '.pyi']
    commands:
      test: "uv run pytest -q {path}"
      lint: "uv run ruff check {path}"
      types: "uv run mypy --strict {path}"
  # A command containing {path} runs per path and its output is labelled against the finding id;
  # one without it runs once per gather and is emitted repo-wide with no id. A path no toolchain
  # covers spawns NO subprocess — its finding degrades to `no_oracle` with a visible reason,
  # instead of collecting exit codes from tools that never parsed the file.

second_opinion:
  models: []                 # e.g. [codex], [antigravity], or [codex, antigravity] — cross-model second-opinion voters
  # codex:       { hermetic: true, output_schema_path: .claude/schemas/second-opinion-finding.schema.json }
  # antigravity: { model: "Gemini 3.6 Flash (High)" }   # free-text agy --model name (interview-time-pinned)

anti_rot:
  enabled: true
  threshold: 0.7             # adaptive — adjusts ±0.05 based on accept/reject ratio

context_lint:
  strict: true               # warn on overrun | block

memory:
  files: [failures.md, wiki.md]

adaptive:
  disable_telemetry: false   # opt-out per ADR-005; 100% local capture
  audit_session_threshold: 30  # SessionStart hint after N axis overrides
  audit_days_threshold: 14     # SessionStart hint after N days without audit
```

All adaptive features are 100% local. `tests/unit/test_no_network.py` asserts no socket call during telemetry emit, audit, or SessionStart hook execution (ADR-005 positive obligation).

Run `/harness-maker:make` again and choose **Update** (same settings, pick up template improvements) or **Full reconfigure** to change any dimension.

<a id="second-brain-setup"></a>
### Obsidian Second Brain

`second_brain` connects a Markdown/Obsidian vault as a typed knowledge graph for
stage-aware memory. `hm-research`, `hm-plan`, `hm-review`, and `hm-wrapup` use
different note types (`reference`, `project`, `decision`, `preference`,
`failure`, `journal`) instead of loading the whole vault. Writes are full
Markdown writes inside configured `write: true` folders only. Configure narrow
folders: the allowlist is trusted completely, with no per-write confirmation or
backup. For multiple projects sharing one vault, give every project a distinct
`project_id` and put writable folders under a path segment with the same value
(for example `Projects/my-app`). harness-maker rejects writable Second Brain
folders that do not include the configured `project_id`, which keeps one
project from writing into another project's note namespace.

**Setup walkthrough**

1. **At interview time** — when prompted for `vault_path`, supply the absolute
   path to your Obsidian vault root (or a not-yet-created subfolder of it; the
   harness creates the subfolder on first write iff the parent has
   `.obsidian/`). The interview then asks for `project_id` and a writable
   folder, defaulting to `99_HM/{project_id}/` (matches the `99_*/01_*`
   numeric-prefix organization style).
2. **Post-install adjustment** — run
   `harness-maker configure-second-brain --check`, which inspects state and
   returns guidance JSON naming only what is missing (the former
   `hm:configure` slash command was retired in 0.64.0). To add a folder non-interactively, call
   `harness-maker configure-second-brain --add-folder 99_HM/my-project/`.
3. **Existing harnesses upgraded from a pre-fix release** — the loader now
   tolerates `folders: []` (logs a one-shot warning + remediation hint
   pointing at `harness-maker configure-second-brain --add-folder`); writes raise `SecondBrainError` with the
   same hint instead of an obscure "not under a configured write folder"
   message.

Internals: the rendered `harness.yaml` carries a provenance frontmatter block;
all readers route through `harness_maker.io_utils.load_harness_yaml` (the
canonical multi-document-tolerant loader) to avoid the parser-strategy drift
that produced the original bug.

---

## Targets

`targets` is a multi-select. Choose `claude-code`, `codex`, or both. Claude Code is the default; Codex adds runtime-specific assets while preserving the same preset, workflows, skills, reviewers, and safety model.

**The Cursor target was removed in 0.63.0.** A `cursor` entry in `targets` (or `--targets`) is dropped with one warning per `make` run. Unedited `.cursor/` files from an earlier render are deleted; files you edited are kept and reported, and no longer maintained.

### Recommended model

`harness.yaml.recommended_model` defaults to `opus` and propagates to agent frontmatter. The harness does **not** rewrite prompts to be model-agnostic — `<thinking>` blocks and Claude-specific patterns are preserved deliberately.

### Codex target

Run `/harness-maker:make` and pick `targets: [codex]` or include `codex` with the other targets. The renderer adds:

- `AGENTS.md` — Codex's top-level project instruction file, rendered without YAML frontmatter so Codex displays clean instructions.
- `.codex/config.toml` and `.codex/agents/*.toml` — Codex-native configuration and agent registrations.
- `.codex/hooks.json` — Codex hook wiring, including Codex-specific permission events and file-edit tool matchers.
- `.agents/skills/*/SKILL.md` — the existing harness skills plus stage, workflow, and loop trigger skills in the layout Codex discovers.

Codex TOML files are rendered as pure TOML, not markdown-with-frontmatter. `AGENTS.md` uses block-merge markers so user additions survive re-renders, while `.codex/*.toml` files are regenerated from the selected target configuration.

**Structured questions in Codex:** Stage and loop skills instruct the agent to use the `request_user_input` tool for interview questions. This tool is available in Plan mode by default. To enable it in Code mode, add `default_mode_request_user_input = true` under `[features]` in `.codex/config.toml`. If the tool is unavailable at runtime, the agent falls back to asking in its response text.

---

## Reconcile rules (re-rendering an existing harness)

Re-running `/hm:make --update` (or `/harness-maker:make`) on an existing harness uses a hash-driven KEEP rule. Each generated file carries a `content_hash` of what was rendered. If the file still matches it, the file is "ours" and takes the new template. If you edited it, it is "theirs": it is kept and the run prints `orphan-sweep KEPT <path> … manual review needed` or a reconcile KEEP line.

To take the new template for a file you edited, move your changes into an `@hm:user:*` block (preserved across renders) or delete the file, then run `/hm:make --update` again. Do not delete `.claude/harness.yaml` to force a refresh: it is the source of truth for your preset, targets and answers.

**`@hm:harness:*` inverted markers (0.12.0)** — for files harness-maker owns only in part (originally the foreign-AI-config import, since deleted), content INSIDE `@hm:harness:<id>` markers is harness-owned (replaced on every render); content OUTSIDE is user-owned (byte-for-byte preserved). The block-merge parser dispatches per file extension: HTML comments for `.md`/`.mdc`, `# @hm:harness:` for `.yml`/`.yaml`, top-level `_hm_harness` JSON key for `.json`. 0.11.x files (frontmatter `generated_by: harness-maker` + zero `@hm:harness:*` markers) are treated as wholly harness-owned on first encounter post-upgrade and re-rendered into the new marker family (ADR-009 amendment).

---

## Observability

All observability is 100% local — nothing is transmitted externally.

| File | Contents |
|---|---|
| `.claude/observability/dashboard.md` | AI-readiness score, dimension breakdown, ranked action items |
| `.claude/observability/metrics-YYYY-MM-DD.jsonl` | Per-turn telemetry (cache hit %, tool calls, durations) — date-rotated daily (ADR-103, 0.7.1). Pre-0.7.1 `metrics.jsonl` is read as the trailing legacy shard. |
| `.claude/observability/refresh/raw-*.jsonl` | Anti-rot crawl evidence (accepted / rejected items) |
| `.claude/observability/security/findings-*.jsonl` | 7-gate security scan findings |
| `.claude/observability/adaptive/overrides.jsonl` | `harness_yaml_override` events with `schema_version: 1`, dual capture sites (re-render exit primary + SessionStart secondary), dedup-keyed |
| `.claude/observability/adaptive/last-audit.txt` | Last personalization-audit run timestamp (that layer now runs inside `/hm:health`) |
| `.claude/observability/second-opinion.jsonl` | One row per cross-model second-opinion call (`finding_ref: "n/a"`) plus one row per finding disposition (`finding_ref` set). Both carry `status: "invoked"`, so `finding_ref` is the only discriminator — aggregate the loss rate as `(skipped + failed) / total`, **per model**, excluding `stage: "health"` rows |
| `.claude/observability/.ledger-exclusions.json` | Optional. A list of `{key, value, reason}` predicates (`key` is `run_id`, `slug` or `stage`) naming rows the aggregates must ignore — synthetic rows from a past leak, a known-bad run. Read by `harness_maker.ledger_exclusions`, the single reader for both the second-opinion ledger and the verifier-discrimination aggregates. A malformed file **fails open with a loud stderr line**: excluding nothing loudly beats a silently empty aggregate, which is indistinguishable from having nothing to exclude. Filtered reports publish `exclusions: {applied, rows_dropped}` so a filtered number cannot be mistaken for an unfiltered one |

Run `/hm:health` to regenerate the dashboard on demand.

---

## Marketplace

Both runtimes install from this repository's marketplace (see [Quickstart](#quickstart)):

- `.claude-plugin/plugin.json` — Claude Code plugin spec
- `.codex-plugin/plugin.json` — Codex plugin spec

The Python engine is also on PyPI (`uv tool install harness-maker`) for CI and headless use.
To run a local clone instead:

```bash
uv tool install /path/to/harness-maker            # CLI from a clone
claude --plugin-dir /path/to/harness-maker        # Claude Code, plugin from a clone
```

A `--plugin-dir` install is skipped by the [self-heal](#updating): hooks rendered from a clone
point at the clone.

---

## Stability

harness-maker is on `0.x` and stays there until enough projects depend on it that a 1.0 commitment is honest (see [ADR-001 in `work-docs/PLAN-oss-readiness-audit.md`](work-docs/PLAN-oss-readiness-audit.md)).

**Frozen surfaces** — these will not break in any 0.x.minor without a deprecation cycle:

- **Slash command names**: `/hm:research`, `/hm:spec`, `/hm:execute`, `/hm:wrapup`, `/hm:health`, `/hm:metrics`, `/hm:help`, `/hm:uninstall`, `/harness-maker:make`.
- **`harness.yaml` top-level keys**: `targets`, `preset`, `locale`, `reviewers`, `skills`, `agents`, `worktree`, `anti_rot`, `observability`, `ref_folders`, `second_brain`, `recommended_model`.
- **Plugin manifest schemas**: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json` — fields covered by each marketplace's published spec.
- **Local-only telemetry guarantee** — see [`PRIVACY.md`](PRIVACY.md). A documented-vs-actual mismatch is treated as a P0 bug.

**Everything else may break in any 0.x.minor.** Internal Python APIs, file formats under `.claude/observability/`, template contents, ADR numbering, reviewer prompt phrasing, interview wording. Pin a specific release (`uvx --from harness-maker==0.17.0 ...`) if reproducibility matters before 1.0.

**What "broken" looks like in practice**: read [`CHANGELOG.md`](CHANGELOG.md). Patches inside a single minor (e.g., 0.15.0 → 0.15.3) have included fixes that rolled forward without a deprecation; that's the kind of velocity 0.x is for.

---

## FAQ

**Q: Why Python? My project is Rust / Node / Go.**
The hooks (`permission_gate`, `worktree_gate`, `telemetry`) call `uv run python -m harness_maker.*` at PreToolUse / PostToolUse boundaries. This doesn't touch your project's toolchain — `uv` and `harness_maker` need to be on the path, but only to run hooks. Your project's build system is untouched.

**Q: Why does it require `uv`?**
`uv` gives a hermetic, fast Python environment without polluting the system or your project's virtualenv. Hooks run in milliseconds without activating anything.

**Q: Will harness-maker overwrite my hand-edits when I re-render?**
No. Every generated file carries a `content_hash` in its provenance frontmatter. Re-render compares the new template's hash against the file on disk. If they differ — meaning you edited the file — it keeps yours. See [Reconcile rules](#reconcile-rules-re-rendering-an-existing-harness).

**Q: What's the difference between `Side` and `Production`?**
`Side` is lean: 1 reviewer (code), verify-before-completion optional, worktree isolation off. `Production` is thorough: 5 reviewers, verify required, worktree isolation on, security on high-finding = block. Isolation is a single `worktree.enabled` boolean either preset can override (`--worktree` / `--no-worktree`, or `worktree.enabled` in `harness.yaml`). Both share the same anti-rot and caching defaults.

**Q: Does anti-rot ever auto-apply?**
Never. Every anti-rot item surfaces via a structured question (`AskUserQuestion` in Claude Code) in `/hm:health`'s anti-rot layer. There is no `--auto-apply` flag and no plan to add one. The rationale: a wrong patch is worse than a stale harness.

**Q: Can I use only Claude Code? Only Codex?**
Yes. `targets` is a multi-select at the interview. Claude Code uses `.claude/`; Codex adds `AGENTS.md`, `.codex/`, and `.agents/skills/`.

**Q: Do my prompts or telemetry leave my machine?**
No. `metrics.jsonl`, dashboard, and security findings are written to `.claude/observability/` locally. Anti-rot crawls *read* public sources (Anthropic blog, arxiv, GitHub, OSV.dev) but never uploads anything.

**Q: How do I pick up template improvements after a `/plugin update`?**
Run `/hm:make --update`. Files you never edited take the new templates; files you edited are kept and listed as `KEPT`. See [Updating](#updating) for what breaks if you skip this, and [Reconcile rules](#reconcile-rules-re-rendering-an-existing-harness) for taking a template over your edits.

**Q: What are `mechanical_checks` and when should I use them?**
Shell commands listed under `reviewers.mechanical_checks` in `harness.yaml` run as part of `hm check`, which `/hm:execute` runs before its review step and `/hm:wrapup` runs as its gate — before any LLM reviewer spawns. A non-zero exit fails the check. Use them for fast, deterministic gates (lint, type-check, unit test) that shouldn't waste LLM tokens when the basics are broken. The list is user-managed; harness-maker never populates it automatically. They are a hard gate, not part of the fix loop.

**Q: Which Python does `hm check` run my tests with?**
The project's own `.venv/bin/python`, in the directory the check runs in — with per-task worktrees that is `.worktrees/<slug>/`, which does not share the main checkout's `.venv`. harness-maker's own calls are spelled `uv run --no-project --with <plugin> …`, so they never create a `.venv` or a `uv.lock` in your project. The one exception is a project that tracks a `uv.lock` in git: there `hm check` runs `uv sync --frozen --inexact` first, which creates or updates `.venv` and never rewrites the lock. In any other project, give the worktree its own gitignored `.venv` with pytest (or a CI gate command that runs pytest); without one `hm check` stops as degraded and says what is missing. Gate commands get that `.venv/bin` first on `PATH`.

**Q: Why doesn't harness-maker rewrite prompts to be model-agnostic?**
The prompts are tuned for `opus` — `<thinking>` blocks, role framing, chain-of-thought structure. Rewriting for model-neutrality would degrade quality on the recommended model for hypothetical gains on others. Override `recommended_model` in `harness.yaml` if you want a different model; the prompts remain as-is.

---

## Personalization Architecture

harness-maker 0.12.0 introduces three tracks of personalization depth:

- **Detection Depth (Track A)** — `harness_maker.profile.profile()`
  detects stack (12+ languages), framework, package manager, and CI
  provider. Results land in `ProjectProfile` and feed the recommendation
  framework. Cache at `~/.cache/harness-maker/profile-<repo-hash>.json`
  (manifest-mtime invalidation + 24h TTL).

- **Adaptive (Track B start)** —
  `harness.yaml.adaptive.disable_telemetry: false` (opt-out per
  ADR-005) enables override telemetry. The personalization-audit layer
  scores your harness composite (0–100; Bronze < 40 < Silver < 65 <
  Gold < 85 ≤ Platinum) and surfaces ranked action items with
  evidence. SessionStart drift hint fires after 30 overrides or 14
  days without an audit.

All adaptive features run **100% locally** — no network calls
(asserted by `tests/unit/test_no_network.py`).

0.12.1 patch extended `CACHED_MANIFESTS` with literal filenames from `STACK_GLOB_MANIFESTS` (`stack.yaml`, `package.yaml`) so Haskell projects now properly invalidate the profile cache on those manifests' mtime bump.

---

## Roadmap

**Done (0.12.0–0.12.1):**
- Track A (Detection Depth): 12+ stacks/frameworks/pkg-mgr/CI
- Track D (Foreign AI Config Migration): 6 config types, `@hm:harness:*` markers, 0.11.x migration (the importer was later deleted; the markers remain)
- Track B-start (Adaptive): override telemetry, the personalization-audit rubric, SessionStart drift surface

**Next (0.13.0 — Track B completion):**
- Track B-extra: B2 permission-frequency capture + B3 reviewer-signal aggregation
- `github/spec-kit` external e2e fixture vendoring (currently pytest.skip with TODO)

**Future (0.14.0+ — Track C strategic expansion, ranked by user value):**
- C2 privacy/regulated tier (HIPAA/PCI/GDPR — enterprise entry barrier)
- C1 team-profile axis (solo vs small-team vs large-team)
- C3 code-style detection (docstring conventions, naming patterns)
- C4 cross-project user-defaults
- C5 per-developer overlay in shared harness

**Deferred-by-data:**
- Rubric v0 calibration after 30+ projects accumulate personalization-audit runs (passive trigger)

**Standing items:**
- PyPI publish — remove the editable-from-clone requirement.
- Claude Code + Codex Marketplace listings — submit all plugin manifests.
- User-configurable anti-rot repo list — `harness.yaml.anti_rot.github_repos` to track additional Claude Code ecosystem repos beyond the default.
- Demo screencast — record a first-install + `/hm:spec` → `/hm:wrapup` session.
- `Enterprise` preset — stricter security gates, `block` SPEC strictness that cannot be overridden.

---

## Development

```bash
uv sync
uv run pytest                       # full suite
uv run ruff check src/ tests/       # lint
uv run ruff format src/ tests/      # format
uv run mypy --strict src/           # type check
bash .claude-verify.sh all          # phase-by-phase exit criteria + final acceptance
```

---

## Contributing

See [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) for adding skills/agents/presets, test patterns, and the PR checklist (including the 4-file version bump invariant).

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the 19 mechanisms (M1-M19) behind the system.

---

## License

MIT — see [LICENSE](LICENSE).
