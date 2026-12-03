"""harness-maker CLI entrypoint."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

import typer
import yaml
from jinja2 import TemplateError

from harness_maker import i18n, world_model
from harness_maker.block_merge import MergeReport
from harness_maker.interview import (
    CheckConfigError,
    LoopConfigError,
    WorldModelConfigError,
    _input_or_empty,
    _parse_autonomy,
    answers_from_harness_yaml,
    interview,
    parse_check,
    parse_loop,
    parse_world_model,
)
from harness_maker.io_utils import atomic_write, load_harness_yaml
from harness_maker.locate import compare_version
from harness_maker.locate import resolve as resolve_plugin
from harness_maker.models import (
    Blueprint,
    InterviewAnswers,
    LoopConfig,
    Preset,
    Target,
    WorldModelConfig,
)
from harness_maker.profile import profile
from harness_maker.reconcile import (
    OrphanSweepReport,
    backup,
    parse_frontmatter,
    reconcile,
    sweep_orphans,
)
from harness_maker.render import (
    DEFAULT_FREEZE_TIME,
    render,
    render_stale_hooks_json_bytes,
    resolve_output_path,
)
from harness_maker.synthesize import synthesize
from harness_maker.verify import verify

app = typer.Typer(
    help="harness-maker — project-tailored Claude Code harness generator",
    no_args_is_help=False,
)


@app.command()
def make(
    target: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Target project directory (defaults to cwd)",
    ),
    autoloop: bool = typer.Option(False, "--autoloop", help="Use defaults silently"),
    reinterview: bool = typer.Option(
        False,
        "--reinterview",
        help=(
            "Force the interactive interview even when an existing "
            ".claude/harness.yaml is present. Default: silently reuse prior "
            "answers on re-render."
        ),
    ),
    update: bool = typer.Option(
        False,
        "--update",
        help=(
            "Re-render silently using existing .claude/harness.yaml answers "
            "(no interview). Errors if .claude/harness.yaml is absent — "
            "run harness-maker make (without --update) for initial setup. "
            "--reinterview overrides --update when both are set."
        ),
    ),
    preset_override: str | None = typer.Option(
        None,
        "--preset",
        help="Override preset for this run: 'Side' or 'Production'. Reuses "
        "all other answers from harness.yaml when present.",
    ),
    locale_override: str | None = typer.Option(
        None,
        "--locale",
        help="Override locale tag (e.g., 'ko', 'en', 'ja'). Free-text; "
        "unknown locales fall back to English at runtime.",
    ),
    strictness_override: str | None = typer.Option(
        None,
        "--strictness",
        help="Override SPEC gate strictness: 'block' or 'warn'. Default derives from "
        "the preset (Production=block, Side=warn).",
    ),
    targets_override: str | None = typer.Option(
        None,
        "--targets",
        help="Override IDE targets (comma-separated): 'claude-code', "
        "'codex', or 'claude-code,codex'. 'cursor' was removed in 0.63.0: it is "
        "dropped with a warning.",
    ),
    grade_threshold_override: str | None = typer.Option(
        None,
        "--grade-threshold",
        help="Review grade gate: A (strict) | B (moderate) | C (relaxed).",
    ),
    domains_override: str | None = typer.Option(
        None,
        "--domains",
        help="Comma-separated domain packs: python, tauri, react, ...",
    ),
    mechanical_checks_override: str | None = typer.Option(
        None,
        "--mechanical-checks",
        help="Semicolon-separated pre-review commands.",
    ),
    default_model_override: str | None = typer.Option(
        None,
        "--default-model",
        help=(
            "Floor fallback Claude model: opus | sonnet | haiku. "
            "Per-agent overrides go in harness.yaml > agent_models."
        ),
    ),
    recommended_model_override: str | None = typer.Option(
        None,
        "--recommended-model",
        help="[DEPRECATED — use --default-model. Removed no earlier than 0.17.0 per ADR-012.]",
    ),
    focus_override: str | None = typer.Option(
        None,
        "--focus",
        help="Primary work focus: feature|bugfix|security|performance|refactoring.",
    ),
    wrapup_docs_override: str | None = typer.Option(
        None,
        "--wrapup-docs",
        help="Semicolon-separated doc paths for wrapup to update (e.g. CHANGELOG.md;TODO.md).",
    ),
    comprehension_depth_override: str | None = typer.Option(
        None,
        "--comprehension-depth",
        help=(
            "Interview disclosure depth: minimal | standard | deep. Controls how much of "
            "the plan/spec interview's design picture is shown. Omitted → leave existing value."
        ),
    ),
    worktree_override: bool | None = typer.Option(
        None,
        "--worktree/--no-worktree",
        help=(
            "Run every /hm: stage inside a per-task worktree on branch hm/<slug> "
            "(on) or on the current branch (off). Omitted → keep the existing "
            "value, or the preset default on a fresh install. Turning it OFF is "
            "refused while in-flight task worktrees would be stranded."
        ),
    ),
    autonomy_level_override: str | None = typer.Option(
        None,
        "--autonomy-level",
        help=(
            "Autonomy level: ask | gated | auto_safe | auto_full. Only auto_full lets the "
            "spec stage stamp a SPEC, and execute and `hm check` proceed on an unstamped one, "
            "without asking (unattended runs such as the bench). Omitted → leave existing value."
        ),
    ),
    world_model_name_override: str | None = typer.Option(
        None,
        "--world-model-name",
        help="Name you call this project's world model by (default 'Maker'). The handle "
        "is derived from it unless --world-model-handle is given.",
    ),
    world_model_handle_override: str | None = typer.Option(
        None,
        "--world-model-handle",
        help="Invocation handle for the world model skill (/<handle>, $<handle> on Codex): "
        "a-z, 0-9 and single hyphens; shipped skill names and 'hm-' are reserved.",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Print what would be installed; do not write files.",
    ),
    require_version: str | None = typer.Option(
        None,
        "--require-version",
        help=(
            ">=X.Y constraint on the installed harness-maker plugin. "
            "Exit 2 before any work if the resolved version is older. "
            "See `harness-maker locate --help` for resolution rules."
        ),
    ),
) -> None:
    """Generate or refine the project harness at TARGET/.claude/."""
    # PLAN-locate-cli-version-gate ADR-002 + REVIEW-2026-05-21 fixes:
    # - Resolve against `target` (not Path.cwd()) so the gate matches the
    #   project the user is operating on (F7).
    # - Exit 3 (not 2) when no install found to match locate's contract (F2).
    # - Multi-IDE recovery message — installed_plugins.json only holds Claude
    #   Code entries, but Codex users may share that JSON or run their own
    #   update flows; list both commands so the user picks (F17).
    # - Actionable "what to do" pointer for the no-install case (F18).
    if require_version is not None:
        entry = resolve_plugin(cwd=target.resolve())
        if entry is None:
            typer.echo(
                "harness-maker: --require-version specified but no installed "
                "plugin entry found (checked ~/.claude/plugins/installed_plugins.json). "
                "See docs/BOOTSTRAP.md for install instructions.",
                err=True,
            )
            raise typer.Exit(3)
        try:
            ok = compare_version(entry.version, require_version)
        except ValueError as e:
            typer.echo(f"harness-maker: --require-version invalid ({e})", err=True)
            raise typer.Exit(2) from None
        if not ok:
            typer.echo(
                f"harness-maker installed={entry.version} "
                f"(marketplace={entry.marketplace}) "
                f"required=>={require_version} — to update: "
                "`claude plugin update harness-maker` (Claude Code), or "
                "`codex plugin update harness-maker` (Codex CLI)",
                err=True,
            )
            raise typer.Exit(2)

    # ADR-013 (PLAN-model-routing-multi-ide): turn the documented footgun
    # `[fail:snapshot-regen-inside-worktree]` (count:4) into enforced
    # prevention. Reject `--update` if cwd is inside a `.worktrees/`
    # ancestor — running regen from a worktree corrupts state because the
    # regen reads/writes the wrong working tree.
    #
    # Accepted risk: an explicit `target` argument pointing to a worktree
    # path (e.g. `make ./.worktrees/foo --update` from a clean cwd) is NOT
    # blocked. Adding that check would break harness-maker's own dogfood
    # sandbox regen pipeline (`tests/e2e/sandbox` lives inside the worktree
    # during local dev). Documented in REVIEW-... 2026-05-18.
    #
    # Bypass for CI / programmatic runs: HARNESS_MAKER_BYPASS_WORKTREE_GUARD=1.
    if update and not os.environ.get("HARNESS_MAKER_BYPASS_WORKTREE_GUARD"):
        try:
            cwd = Path.cwd().resolve()
        except OSError as exc:
            typer.echo(f"[ERROR] cannot resolve cwd: {exc}", err=True)
            raise typer.Exit(code=1) from exc
        for ancestor in [cwd, *cwd.parents]:
            if ancestor.name == ".worktrees":
                typer.echo(
                    f"[ERROR] Snapshot regen invoked from inside .worktrees/ — "
                    f"this corrupts state.\n"
                    f"        Run from the main repo root instead:\n"
                    f"          cd <repo-root>\n"
                    f"          uv run harness-maker make . --update\n"
                    f"        (cwd={cwd})\n"
                    f"        (CI/programmatic: set HARNESS_MAKER_BYPASS_WORKTREE_GUARD=1)",
                    err=True,
                )
                raise typer.Exit(code=1)
    existing_yaml = target / ".claude" / "harness.yaml"
    # Phase 9 (personalization-depth) — primary capture site for axis-level
    # overrides. Snapshot BEFORE any writes so the diff later picks up
    # changes from CLI overrides + interview + reconcile. Captured even
    # when /hm:configure dispatched without per-axis flags (e.g., domain
    # add): the synthesize step may still mutate the yaml.
    pre_yaml_body = _load_harness_yaml_body(existing_yaml)
    if update and not reinterview and not existing_yaml.is_file():
        typer.echo(
            f"No {existing_yaml.relative_to(target)} found — "
            "run harness-maker make (without --update) for initial setup.",
            err=True,
        )
        raise typer.Exit(code=1)
    # SPEC-loop-opt-in ADR-002: resolved BEFORE answers and before any write, so a
    # malformed `loop` block stops the render with nothing touched (AC-011).
    existing_loop = _resolve_existing_loop_or_exit(existing_yaml)
    # SPEC-world-model-name ADR-001: same contract — an invalid `world_model` stops the
    # render before any write, instead of re-rendering under the default handle.
    _check_existing_world_model_or_exit(existing_yaml)
    p = profile(target)
    # Re-render path: silently reuse prior interview answers from harness.yaml
    # so locale / strictness / custom workflows / reviewer-enablement survive
    # without re-prompting. --reinterview forces fresh prompts; --autoloop
    # only kicks in for first-time installs (no harness.yaml yet).
    # Defined on BOTH branches: the `--reinterview` autonomy re-apply below reads it, and a
    # name assigned only inside the `else` would be a latent NameError the moment that block
    # stops being reachable exclusively via `reused is None`.
    effective_autoloop = autoloop or (not sys.stdin.isatty())
    reused = None if reinterview else answers_from_harness_yaml(existing_yaml)
    if reused is not None:
        a = reused
        typer.echo(f"reusing settings from {existing_yaml.relative_to(target)}")
    else:
        # Fresh install + non-tty stdin (e.g., invoked via Claude Code slash
        # command, where AskUserQuestion isn't piped through) → auto-flip to
        # autoloop defaults instead of hanging on the interactive prompt.
        if effective_autoloop and not autoloop:
            typer.echo("non-tty stdin detected; using --autoloop defaults")
        a = interview(p, autoloop_mode=effective_autoloop)
        if existing_loop is not None:
            # IRR-002: only a project with no harness.yaml on disk gets the fresh default;
            # --reinterview and the unloadable-file fallback land here and keep the file's
            # value. Re-read AFTER the interview, which can block on a prompt, so an edit
            # made meanwhile is not overwritten by the pre-interview snapshot. The reuse
            # path needs none of this: answers_from_harness_yaml already parsed `loop`.
            existing_loop = _resolve_existing_loop_or_exit(existing_yaml)
            if existing_loop is not None:
                a = a.model_copy(update={"loop": LoopConfig(enabled=existing_loop)})
    # ADR-012 deprecation: --recommended-model is a back-compat alias for
    # --default-model. Emit DeprecationWarning on use; new code should use
    # --default-model. Removal no earlier than 0.17.0.
    if recommended_model_override is not None:
        import warnings

        warnings.warn(
            "--recommended-model is renamed to --default-model. The old name "
            "will be removed no earlier than 0.17.0 (ADR-012, "
            "PLAN-model-routing-multi-ide).",
            DeprecationWarning,
            stacklevel=2,
        )
        if default_model_override is None:
            default_model_override = recommended_model_override
    a = _apply_dimension_overrides(
        a,
        preset_override=preset_override,
        locale_override=locale_override,
        strictness_override=strictness_override,
        targets_override=targets_override,
        grade_threshold_override=grade_threshold_override,
        domains_override=domains_override,
        mechanical_checks_override=mechanical_checks_override,
        recommended_model_override=default_model_override,
        focus_override=focus_override,
        wrapup_docs_override=wrapup_docs_override,
        comprehension_depth_override=comprehension_depth_override,
        worktree_override=worktree_override,
        autonomy_level_override=autonomy_level_override,
        world_model_name_override=world_model_name_override,
        world_model_handle_override=world_model_handle_override,
    )
    _warn_world_model_handle_taken(target, a)
    _warn_removed_cursor_inputs(pre_yaml_body, targets_override, a, target)
    # SPEC-hm-overhaul-p1 AC-007 / IRR-006: once per make, read from the file as the user left it.
    from harness_maker.inert_keys import inert_key_warnings

    for line in inert_key_warnings(pre_yaml_body):
        typer.echo(f"warn: inert key {line}", err=True)
    # Seed `toolchains` from manifest detection, fill-if-empty (ADR-007). Placed AFTER the
    # override pass so a `--preset` rebuild cannot discard what we just seeded, and so a
    # user-authored value round-tripped from harness.yaml wins — `seed_toolchains` returns the
    # existing list untouched whenever it is non-empty.
    from harness_maker.profile import seed_toolchains

    a = a.model_copy(update={"toolchains": seed_toolchains(list(a.toolchains), target)})
    # Phase 6 (ADR-008): make-time enablement preflight for EXISTING harnesses.
    # `--reinterview` bypasses the answers_from_harness_yaml round-trip, so an
    # explicit on-disk opt-out/opt-in would be lost and the preset default would
    # silently re-impose it (REVIEW security P2). Re-apply the on-disk explicit
    # bool; if on-disk is absent, drop the preset default so key-ABSENT becomes the
    # migration signal handled by the preflight below.
    if reinterview and existing_yaml.is_file():
        # (worktree is deliberately NOT re-applied here — `_apply_worktree_enabled` is
        # the single place that reads the on-disk decision. Re-applying it here ran AFTER
        # `_apply_dimension_overrides` and AFTER the interview, so it silently discarded
        # both `--worktree/--no-worktree` and the fresh `_ask_worktree` answer, inverting
        # the documented CLI-flag > disk > preset-default precedence on exactly the
        # existing harnesses the migration targets.)
        # The interview no longer asks `autonomy` (SPEC-hm-diet); keep the on-disk block so
        # `--reinterview` does not rewrite it to the default, unless `--autonomy-level` was given.
        _disk_autonomy = pre_yaml_body.get("autonomy")
        if isinstance(_disk_autonomy, dict) and autonomy_level_override is None:
            a = a.model_copy(update={"autonomy": _parse_autonomy(_disk_autonomy)})
    # PLAN-plan-interview-comprehension ADR-002, `--reinterview` arm. `--reinterview` sets
    # `reused = None`, so `answers_from_harness_yaml` — and with it the read-side overlay
    # that ADR-002 exists to provide — never runs, and `interview()` cannot re-ask because
    # ADR-003 deliberately adds no install-time question. Without this the block is
    # `_preset_extras`'s `standard` and the emitter writes it back over the user's file:
    # a `depth: minimal` opt-out (the zero-cost escape ADR-005 leans on) is destroyed and a
    # `deep` user is silently downgraded, with no diagnostic. UNCONDITIONAL, unlike the
    # `autonomy` repair above: depth is never interview-asked, so there is no fresh answer
    # to discard. GATED ON THE FLAG, like the neighbouring `autonomy` repair: an earlier
    # version was unconditional on the premise that `_apply_dimension_overrides` runs
    # afterwards and the flag would still win. **That premise was inverted** — the override
    # pass is called at the top of `make` (line ~376), well BEFORE this block, so an
    # unconditional re-apply overwrote `--comprehension-depth` with the disk value, and with
    # `standard` when the file had no key at all. The flag was not merely ignored; its
    # opposite was persisted.
    if reinterview and existing_yaml.is_file() and comprehension_depth_override is None:
        from harness_maker.interview import _dig, _parse_comprehension

        a = a.model_copy(
            update={
                "interview": {
                    **a.interview,
                    "comprehension": _parse_comprehension(
                        _dig(pre_yaml_body, "interview", "comprehension"), existing_yaml
                    ),
                }
            }
        )
    # PLAN-worktree-side-defaults ADR-003/006: THE choke point. Every path that can
    # change the isolation value — preset flip, --worktree/--no-worktree, the
    # interview answer, /hm:configure's dispatched flags, and the migration below —
    # converges here, immediately before synthesize. Guarding one producer and not
    # the others is the P0 both second-opinion models found: ADR-005 removes the
    # rendered finalize/stash recovery instructions from an OFF harness, so any
    # unguarded true->false leaves live task worktrees with no documented way back.
    a = _apply_worktree_enabled(
        a,
        target=target,
        existing_yaml=existing_yaml,
        pre_yaml_body=pre_yaml_body,
        is_existing=(reused is not None or reinterview),
        interactive=not effective_autoloop,
        flag_given=worktree_override is not None,
        asked=(reused is None and not effective_autoloop),
    )
    _refuse_loop_disable_while_live(a, target, existing_yaml)
    bp = synthesize(p, a)
    # full_bp holds the unfiltered blueprint for orphan-sweep: KEEP'd files
    # are still expected on disk (the user owns them now), so we must NOT
    # let the post-reconcile mutation classify them as orphans.
    full_bp = bp
    target_dotclaude = target / ".claude"

    if dry_run:
        keep_set: frozenset[Path] = frozenset()
        merge_set: frozenset[Path] = frozenset()
        if target_dotclaude.exists() and any(target_dotclaude.iterdir()):
            from harness_maker.models import ReconcileDecision

            conflicts = reconcile(target_dotclaude, bp)
            keep_set = frozenset(c.path for c in conflicts if c.decision == ReconcileDecision.KEEP)
            merge_set = frozenset(
                c.path
                for c in conflicts
                if c.decision in (ReconcileDecision.MERGE_BLOCK, ReconcileDecision.MERGE_JSON)
            )
        _emit_dry_run_summary(bp, target_dotclaude, keep_paths=keep_set, merge_paths=merge_set)
        raise typer.Exit(0)

    merge_paths: set[Path] = set()
    merge_json_paths: set[Path] = set()
    keep_paths: set[Path] = set()
    keep_count = 0
    was_existing = target_dotclaude.exists() and any(target_dotclaude.iterdir())
    if was_existing:
        backup(target_dotclaude)
        # Phase 4 (PLAN-onboarding-backup-friction, ADR-005): hide
        # .backup-<ts>/ directories from `git status` so the safety net
        # doesn't surface as repo clutter. Idempotent line-append via the
        # proven worktree.py helper.
        from harness_maker.worktree import _ensure_gitignore_entry

        _ensure_gitignore_entry(target, ".backup-*/")
        conflicts = reconcile(target_dotclaude, bp)
        from harness_maker.models import ReconcileDecision

        keep_paths = {c.path for c in conflicts if c.decision == ReconcileDecision.KEEP}
        merge_paths = {c.path for c in conflicts if c.decision == ReconcileDecision.MERGE_BLOCK}
        merge_json_paths = {c.path for c in conflicts if c.decision == ReconcileDecision.MERGE_JSON}
        keep_count = len(keep_paths)
        new_files = [f for f in bp.files if f.path not in keep_paths]
        bp = bp.model_copy(update={"files": new_files})
    freeze = DEFAULT_FREEZE_TIME if os.environ.get("HARNESS_MAKER_FREEZE") else None
    merge_reports: dict[Path, MergeReport] = {}
    written = render(
        bp,
        target_dotclaude,
        freeze_time=freeze,
        merge_paths=merge_paths,
        merge_json_paths=merge_json_paths,
        merge_reports=merge_reports,
    )
    _write_harness_manifest(target_dotclaude, written)
    # PLAN-worktree-base-artifact-pollution ADR-002: seed the harness-churn
    # .gitignore patterns at make time (new installs) so observability,
    # iter-receipts, loop-context, render-manifest etc. never dirty the base.
    # Idempotent + subsumption-safe; the worktree create path also runs this
    # for existing installs that pre-date the churn set.
    from harness_maker.worktree import _ensure_harness_gitignore

    _ensure_harness_gitignore(target)
    # ADR-005 orphan sweep — delete blueprint-orphaned ours-clean files
    # (legacy commands removed by /hm:make --update). Uses full_bp (with
    # KEEP entries intact) so user-preserved files survive. Runs AFTER
    # render so the manifest is up-to-date for the classifier. The pristine intent skeleton
    # goes first, or the sweep would report it KEPT a line before it is deleted.
    _retire_intent_skeleton(target)
    sweep_report = sweep_orphans(target, full_bp)
    _emit_orphan_sweep_report(sweep_report)
    # ADR-005 (PLAN-permission-deny-and-hooks-wiring): retire the now-unrendered
    # `.claude/hooks/hooks.json`, but ONLY when byte-pristine — the sole deletion
    # path for it. A copy holding user-merged hooks is preserved + warned. The
    # orphan sweep above is guarded (_SWEEP_NEVER_DELETE) and never deletes it.
    _retire_stale_hooks_json(target, full_bp)
    _retire_cursor_leftovers(target, sweep_report)
    _emit_reconcile_report(keep_count, merge_reports)
    # Exempt reconcile-KEPT files from the content_hash check: we deliberately
    # left their on-disk body in place, so the declared hash (describing the
    # template body we *would* have written) isn't ours to verify. Without this,
    # any runtime-mutated KEEP file — e.g. observability/dashboard.md, whose body
    # /hm:health rewrites in place below our frontmatter — hard-fails make.
    # Orphans the sweep KEPT are the same category: no longer in the blueprint and left
    # on disk because the user edited them. Without this, turning a feature off (e.g.
    # `loop.enabled: false`) over an edited file hard-fails make (SPEC-loop-opt-in AC-007).
    kept_orphans = {Path(*p.parts[1:]) for p, _ in sweep_report.kept if p.parts[:1] == (".claude",)}
    errors = verify(target_dotclaude, skip_hash_paths=frozenset(keep_paths | kept_orphans))
    if errors:
        for err in errors:
            typer.echo(f"VERIFY ERROR: {err}", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"harness applied to {target_dotclaude} ({len(bp.files)} files)")
    # Stable machine-parseable summary line for the slash render narrative to parse.
    typer.echo(
        f"render-summary: files={len(bp.files)} keep={keep_count} "
        f"merge={len(merge_reports)} targets={','.join(t.value for t in a.targets)}"
    )
    _emit_install_summary(a, bp)
    _emit_post_make_readiness(target, a.preset, is_fresh=not was_existing)

    # SPEC-retired-wiring: `make` no longer writes `[profiles.cheap|deep]` (the retired loop's
    # profiles) into ~/.codex/config.toml; profiles a user already has are left alone.
    if Target.CODEX in a.targets:
        _emit_codex_hook_trust_notice(target)


@app.command("locate")
def locate_cmd(
    plain: bool = typer.Option(
        False,
        "--plain",
        help="Print installPath only (no JSON, no decoration).",
    ),
    require_version: str | None = typer.Option(
        None,
        "--require-version",
        help=">=X.Y constraint. Exit 2 if installed version is older.",
    ),
) -> None:
    """Resolve the active harness-maker plugin install for the current cwd.

    Single source of truth so external bootstrap scripts don't re-implement
    the resolver and pick the wrong version (see PLAN-locate-cli-version-gate).

    Exit codes: 0 found+ok, 2 version mismatch, 3 no install found.
    """
    entry = resolve_plugin(cwd=Path.cwd())
    if entry is None:
        typer.echo(
            "harness-maker: no installed plugin entry found "
            "(checked ~/.claude/plugins/installed_plugins.json). "
            "See docs/BOOTSTRAP.md for install instructions per IDE.",
            err=True,
        )
        raise typer.Exit(3)

    if require_version is not None:
        try:
            ok = compare_version(entry.version, require_version)
        except ValueError as e:
            typer.echo(f"harness-maker: --require-version invalid ({e})", err=True)
            raise typer.Exit(2) from None
        if not ok:
            typer.echo(
                f"harness-maker installed={entry.version} "
                f"(marketplace={entry.marketplace}) "
                f"required=>={require_version} — to update: "
                "`claude plugin update harness-maker` (Claude Code), or "
                "`codex plugin update harness-maker` (Codex CLI)",
                err=True,
            )
            raise typer.Exit(2)

    if plain:
        typer.echo(str(entry.install_path))
        return

    payload: dict[str, Any] = {
        "marketplace": entry.marketplace,
        "version": entry.version,
        "scope": entry.scope,
        "installPath": str(entry.install_path),
        "gitCommitSha": entry.git_commit_sha,
        "installedAt": entry.installed_at,
    }
    if entry.project_path is not None:
        payload["projectPath"] = str(entry.project_path)
    typer.echo(json.dumps(payload, indent=2))


@app.command("git-status")
def git_status_cmd(
    project_root: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Project root (parent of .claude/). Defaults to cwd.",
    ),
) -> None:
    """Emit the inferred git disposition of the rendered harness roots as JSON.

    The slash command reads this to decide whether to ask the user to commit or
    gitignore the harness. JSON only — never mutates, never commits.
    """
    from harness_maker.git_disposition import compute_git_status

    status = compute_git_status(project_root)
    typer.echo(json.dumps(status.to_dict(), indent=2))


@app.command("git-ignore-roots")
def git_ignore_roots_cmd(
    project_root: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Project root (parent of .claude/). Defaults to cwd.",
    ),
) -> None:
    """Idempotently gitignore the present harness roots (explicit user decision).

    Fails loudly (exit 1) on a non-work-tree or when the append does not take
    effect — an explicit decision must not silently no-op.
    """
    from harness_maker.git_disposition import GitDispositionError, ignore_roots

    try:
        ignored = ignore_roots(project_root)
    except GitDispositionError as e:
        typer.echo(f"git-ignore-roots failed: {e}", err=True)
        raise typer.Exit(1) from e
    if ignored:
        typer.echo(f"gitignored harness roots: {', '.join(ignored)}")
    else:
        typer.echo("git-ignore-roots: no harness roots present to ignore")


@app.command("prune-backups")
def prune_backups_cmd(
    project_root: Path = typer.Argument(  # noqa: B008
        Path("."),
        help="Project root (parent of .backup-*/ directories). Defaults to cwd.",
    ),
    keep_last: int = typer.Option(
        5,
        "--keep-last",
        help="Keep the most-recent N snapshots regardless of age (default 5).",
    ),
    keep_days: int = typer.Option(
        14,
        "--keep-days",
        help="Keep all snapshots younger than N days regardless of rank (default 14).",
    ),
    apply: bool = typer.Option(
        False,
        "--apply",
        help="Actually delete prune candidates. Without this flag, prints a "
        "read-only audit only — no filesystem changes.",
    ),
) -> None:
    """Prune accumulated `.backup-<ts>/` snapshot directories.

    Read-only by default — lists candidates outside the keep-window (a snapshot
    is KEPT if its rank is < --keep-last OR its age in days is <= --keep-days;
    UNION, not intersection) along with their disk usage. Pass --apply to
    actually delete. Symlinks named .backup-* are skipped both at scan time
    and again immediately before deletion (TOCTOU guard).

    This command is the ONLY way to delete backup snapshots; /hm:make never
    auto-prunes. Backup snapshots may contain state not yet committed to git,
    so silent auto-deletion has caused unrecoverable loss in practice.
    """
    import shutil
    import time
    from datetime import datetime
    from pathlib import Path as _Path

    root = _Path(project_root).resolve()
    backups: list[tuple[_Path, float, int]] = []
    for child in root.iterdir() if root.is_dir() else []:
        # REVIEW fix (security-reviewer P1): exclude symlinks at enumeration to
        # prevent a `.backup-evil -> /home/user/.ssh` style traversal. is_dir()
        # follows symlinks by default; an attacker who can write to project_root
        # could plant a dir-symlink that passes the `.backup-` basename gate.
        if child.is_symlink() or not child.is_dir() or not child.name.startswith(".backup-"):
            continue
        try:
            mtime = child.stat().st_mtime
        except OSError:
            continue
        size = _dir_size_bytes(child)
        backups.append((child, mtime, size))

    if not backups:
        typer.echo(f"prune-backups: no .backup-*/ directories under {root}")
        return

    # Sort newest-first by mtime (rank 0 = newest)
    backups.sort(key=lambda x: x[1], reverse=True)
    now = time.time()
    age_cutoff_seconds = float(keep_days) * 86400.0

    candidates: list[tuple[_Path, float, int]] = []
    kept_count = 0
    kept_bytes = 0
    for rank, (path, mtime, size) in enumerate(backups):
        age_sec = now - mtime
        keep = (rank < keep_last) or (age_sec <= age_cutoff_seconds)
        if keep:
            kept_count += 1
            kept_bytes += size
        else:
            candidates.append((path, mtime, size))

    typer.echo(
        f"prune-backups: scanned {len(backups)} .backup-*/ under {root}\n"
        f"  keep window: rank < {keep_last}  OR  age ≤ {keep_days}d (union)\n"
        f"  keeping {kept_count} ({_human_bytes(kept_bytes)}), "
        f"prune candidates: {len(candidates)} ({_human_bytes(sum(s for _, _, s in candidates))})",
    )
    for path, mtime, size in candidates:
        ts = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
        typer.echo(f"  - {path.name}  {_human_bytes(size):>10}  {ts}")

    if not apply:
        # REVIEW fix (ux-reviewer P1): footer must show even when candidates is
        # empty so users always know the run was non-destructive.
        typer.echo(
            "\nRead-only audit (no files removed). Re-run with --apply to delete.",
        )
        return

    deleted = 0
    freed_bytes = 0
    for path, _mtime, size in candidates:
        # REVIEW fix (security-reviewer P1): re-check symlink status immediately
        # before rmtree to close the TOCTOU window between scan and deletion,
        # and re-verify the path is still under root.resolve().
        try:
            real = path.resolve()
        except OSError as e:
            typer.echo(f"WARN: could not resolve {path}: {e}", err=True)
            continue
        if path.is_symlink() or not str(real).startswith(str(root) + os.sep):
            typer.echo(
                f"WARN: skipping {path} — became a symlink or moved outside "
                f"project_root after scan (TOCTOU guard).",
                err=True,
            )
            continue
        try:
            shutil.rmtree(path)
            deleted += 1
            freed_bytes += size
        except OSError as e:
            typer.echo(f"WARN: could not delete {path}: {e}", err=True)
    # REVIEW fix (ux-reviewer P2): report disk savings on --apply success.
    typer.echo(
        f"prune-backups: deleted {deleted}/{len(candidates)} directories, "
        f"freed {_human_bytes(freed_bytes)}.",
    )


def _dir_size_bytes(root: Path) -> int:
    """Recursive total size in bytes; ignores errors per file."""
    total = 0
    for p in root.rglob("*"):
        try:
            if p.is_file():
                total += p.stat().st_size
        except OSError:
            continue
    return total


def _human_bytes(n: int) -> str:
    """Compact human-readable byte size."""
    val = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024 or unit == "GB":
            return f"{val:.1f} {unit}"
        val /= 1024
    # Unreachable — the "GB" branch above always returns. REVIEW (code-reviewer P2)
    # flagged the prior trailing return as dead code; replaced with assert-False
    # so a future loop change that breaks the invariant is caught loudly.
    raise AssertionError("_human_bytes: loop guard invariant broken")


def _emit_dry_run_summary(
    bp: Blueprint,
    target_dotclaude: Path,
    *,
    keep_paths: frozenset[Path] = frozenset(),
    merge_paths: frozenset[Path] = frozenset(),
) -> None:
    """Print what make() would install without writing any files.

    ``keep_paths`` / ``merge_paths`` come from a read-only reconcile pass when
    re-rendering over an existing harness, so the preview shows what the user's
    own edits will preserve (KEEP) or block-merge (MERGE) before they confirm.

    Two things this got wrong, both of which made the preview overstate the change:

    1. **Existence was decided against ``.claude/`` alone.** It walked
       ``target_dotclaude.rglob`` and compared ``fe.path`` against those keys — but
       ``.cursor/``, ``.codex/``, ``.agents/``, ``AGENTS.md`` and the root ``CLAUDE.md``
       are written OUTSIDE ``.claude/``, so every one of them missed the set and was
       reported NEW on every single re-render. On a claude-code+cursor+codex harness that
       is 40-plus files announced as new when nothing about them had changed. Existence
       now goes through ``resolve_output_path`` — the same resolver ``render`` and
       ``reconcile`` use, so the three cannot disagree about where a file lives.
    2. **KEEP and MERGE were also counted as REPLACE.** They are reconcile decisions
       ABOUT files that exist, so every kept or merged file was double-reported: once
       honestly, once as an overwrite that will not happen. The four buckets now
       partition the blueprint, and ``Total`` is their sum.
    """
    keep_n = sum(1 for fe in bp.files if fe.path in keep_paths)
    merge_n = sum(1 for fe in bp.files if fe.path in merge_paths)

    new_count = 0
    replace_count = 0
    for fe in bp.files:
        if fe.path in keep_paths or fe.path in merge_paths:
            continue
        if resolve_output_path(target_dotclaude, fe.path).exists():
            replace_count += 1
        else:
            new_count += 1

    typer.echo("─" * 50)
    typer.echo("DRY RUN — no files will be written")
    typer.echo("─" * 50)
    typer.echo(f"  NEW:     {new_count}")
    typer.echo(f"  REPLACE: {replace_count}")
    typer.echo(f"  KEEP:    {keep_n}   (your edits preserved)")
    typer.echo(f"  MERGE:   {merge_n}   (block-merged into your edits)")
    typer.echo(f"  Total:   {len(bp.files)} files")
    typer.echo("─" * 50)

    cmd_files = [str(f.path) for f in bp.files if str(f.path).startswith("commands/hm/")]
    if cmd_files:
        typer.echo(f"\nSlash commands ({len(cmd_files)}):")
        for c in sorted(cmd_files):
            name = c.replace("commands/hm/", "/hm:").replace(".md", "")
            typer.echo(f"  {name}")


def _emit_install_summary(
    answers: InterviewAnswers,
    bp: Blueprint,
) -> None:
    """Post-install summary with commands, reviewers, and quick-start."""
    try:
        cmd_files = [str(f.path) for f in bp.files if str(f.path).startswith("commands/hm/")]
        reviewer_enabled = answers.reviewers.get("enabled", [])

        typer.echo("\n" + "─" * 50)
        typer.echo("Install summary")
        typer.echo("─" * 50)

        if cmd_files:
            typer.echo(f"\nSlash commands ({len(cmd_files)}):")
            for c in sorted(cmd_files):
                name = c.replace("commands/hm/", "/hm:").replace(".md", "")
                typer.echo(f"  {name}")

        typer.echo(f"\nReviewers active: {', '.join(reviewer_enabled) or '(none)'}")
        typer.echo(f"Grade threshold: {answers.grade_threshold}")

        if answers.mechanical_checks:
            typer.echo(f"Mechanical checks: {'; '.join(answers.mechanical_checks)}")

        typer.echo("\nQuick start:")
        typer.echo("  /hm:spec <task>          — lock what to build and how to verify it")
        typer.echo("  /hm:execute <task>       — tests first, then code, then one review")
        typer.echo("  /hm:wrapup <task>        — verify, record and land the change")
        typer.echo(
            "  /hm:make                 — re-render after a plugin update or a harness.yaml edit"
        )
    except Exception:  # noqa: BLE001 — diagnostic, never fail the make
        pass


def _load_harness_yaml_body(yaml_path: Path) -> dict[str, Any]:
    """Parse a harness.yaml file's body (strips frontmatter) into a dict.

    Returns an empty dict if the file does not exist, lacks a body, or
    fails to parse — Phase 9 telemetry must never be the reason a make
    blocks. Symmetric with ``_load_harness_yaml_body`` round-trips: we
    only diff structures both sides could plausibly produce.
    """
    if not yaml_path.is_file():
        return {}
    try:
        text = yaml_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return {}
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            body = text[end + len("\n---\n") :]
    try:
        parsed = yaml.safe_load(body)
    except yaml.YAMLError:
        return {}
    if isinstance(parsed, dict):
        # Same migration the shared loader applies, so the pre/post diff does not report a
        # retired key as a user-visible removal on the first re-render after an upgrade.
        from harness_maker.io_utils import strip_retired_keys

        return strip_retired_keys(parsed, source=yaml_path)
    return {}


def _write_harness_manifest(target_dotclaude: Path, written: list[Path]) -> None:
    """Write .harness-manifest.json listing all rendered file paths.

    Used by Phase 7 (uninstall) to identify frontmatter-less files like
    settings.json and hooks/hooks.json that lack generated_by markers.
    """
    import json

    from harness_maker import __version__

    project_root = target_dotclaude.parent.resolve()
    files: list[str] = []
    for path in written:
        try:
            files.append(path.resolve().relative_to(project_root).as_posix())
        except ValueError:
            files.append(path.as_posix())
    manifest = {
        "generated_by": "harness-maker",
        "version": __version__,
        "files": sorted(files),
    }
    manifest_path = target_dotclaude / ".harness-manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(manifest_path, json.dumps(manifest, indent=2) + "\n")


def _emit_codex_hook_trust_notice(target: Path) -> None:
    """Codex runs a project hook only after the user trusts that hook's current hash.

    Codex skips an untrusted or modified non-managed hook without a startup warning; the
    only notice is inside the `/hooks` browser. Every handler rendered into
    `.codex/hooks.json` is therefore inert until trusted, and a re-render that changes a
    command string (e.g. the embedded install path) un-trusts it again. Without this line
    the Codex half of the harness can be dead with nothing reporting it — the
    `.claude/hooks/hooks.json` failure mode. Diagnostic only: never fails ``make``.
    """
    try:
        data = json.loads((target / ".codex" / "hooks.json").read_text(encoding="utf-8"))
        count = sum(
            len(group.get("hooks", []))
            for groups in data.get("hooks", {}).values()
            for group in groups
        )
    except Exception:  # noqa: BLE001 — diagnostic, never fail the make
        return
    if count:
        typer.echo(
            f"codex hooks: {count} handler(s) in .codex/hooks.json will not run until trusted — "
            "open `/hooks` in Codex and trust them (the project `.codex/` must be trusted too). "
            "Re-trust after any re-render that changes them."
        )


def _emit_post_make_readiness(target: Path, preset: Preset, *, is_fresh: bool = False) -> None:
    """Run the cheap (skip_llm) ai-readiness scan and surface the top actions.

    Fresh install is severity-aware (ADR-005): quiet one-liner when there are no
    P0/P1 findings — so a clean first install is calm, not a wall of findings —
    but loud (count + the P0/P1 lines) when any P0/P1 is present, so real
    structural failures introduced by render are never buried. Re-render keeps
    the full scan. Wrapped in a broad except so a diagnostic failure never
    breaks ``make``.
    """
    try:
        from harness_maker.ai_readiness import render_terminal_summary, run_ai_readiness

        plan = run_ai_readiness(target, preset=preset, skip_llm=True)
    except Exception as e:  # noqa: BLE001 — diagnostic, never fail the make
        typer.echo(f"\n(ai-readiness scan skipped: {type(e).__name__}: {e})")
        return

    if is_fresh:
        p0p1 = [a for a in plan.actions if a.priority in ("P0", "P1")]
        if not p0p1:
            typer.echo("\nstructural-health: clean (no P0/P1).")
            return
        typer.echo("\n" + "─" * 64)
        typer.echo(f"Structural-health: {len(p0p1)} P0/P1 finding(s) need attention")
        typer.echo("─" * 64)
        for a in p0p1[:5]:
            typer.echo(f"  [{a.priority}] {a.dimension} :: {a.summary}")
            typer.echo(f"        → {a.suggestion}")
        typer.echo("\nNext steps:")
        typer.echo("  • Fix P0 items first, then re-run /harness-maker:make --update.")
        return

    typer.echo("\n" + "─" * 64)
    typer.echo("Initial structural-health scan (LLM judge skipped — see hint below)")
    typer.echo("─" * 64)
    typer.echo(render_terminal_summary(plan, max_actions=5))
    typer.echo("\nNext steps:")
    typer.echo("  • Walk the action list above; fix P0 items first.")


def _apply_worktree_enabled(
    answers: InterviewAnswers,
    *,
    target: Path,
    existing_yaml: Path,
    pre_yaml_body: dict[str, Any],
    is_existing: bool,
    interactive: bool,
    flag_given: bool = False,
    asked: bool = False,
) -> InterviewAnswers:
    """THE single writer of `worktree.enabled` (PLAN-worktree-side-defaults).

    Owns two things that must not be split apart:

    * **ADR-006 migration** — an existing harness whose block predates the collapse.
      Split by how much the legacy block actually says: an explicit
      `feature_branch_workflow` bool is a prior decision and is preserved exactly
      and silently (overwriting it with `false` on a scripted `--update` is what
      would silently disable every legacy Production harness); a `scope`-only block
      is genuinely lossy — the old axis could express *execute-only* isolation and
      the new boolean cannot — so it asks when it can and defaults OFF loudly when
      it cannot.
    * **ADR-003 disable guard** — any effective true→false transition is refused
      when live in-flight work would be stranded, whatever produced it.
    """
    from harness_maker.worktree import (
        _load_sibling_dirs,
        disable_preflight,
        enablement_preflight,
        resolve_worktree_enabled,
    )

    desired = bool(answers.worktree.get("enabled"))
    # `stage=None` — the guard asks "is isolation live for ANY stage?". The default
    # `"execute"` would read a legacy `scope: ["plan"]` harness as OFF and skip the
    # guard entirely, stranding the very worktrees `/hm:plan` created.
    _eff = resolve_worktree_enabled(pre_yaml_body.get("worktree"), stage=None)
    effective = bool(_eff.value) if is_existing else False

    # Precedence, resolved in ONE place: an explicit `--worktree/--no-worktree`
    # (`flag_given`) or a fresh interview answer (`asked`) is a decision made THIS run
    # and outranks everything on disk. Only a silent re-render (`--update`,
    # `--autoloop`) falls through to the disk value — and then rung 1 wins over the
    # preset default, which is what "CLI flag > disk > preset default" means.
    if is_existing and not (flag_given or asked):
        disk = resolve_worktree_enabled(pre_yaml_body.get("worktree"))
        if disk.rung == 1:
            # An explicit on-disk value is never re-derived from a preset default —
            # not even on a `--preset` switch. The preset default applies to a fresh
            # install; after that the file is the source of truth.
            desired = bool(disk.value)
        elif disk.rung == 2:
            # Lossless: an explicit prior decision. Never ask, never override.
            desired = bool(disk.value)
        elif disk.rung == 3:
            legacy_on = bool(disk.value)
            if interactive:
                desired = _ask_keep_legacy_isolation(legacy_on)
            else:
                desired = False
                if legacy_on:
                    typer.echo(
                        "[worktree] migrated the retired `scope` key → "
                        "`worktree.enabled: false`.\n"
                        "  NOTE: /hm:execute no longer isolates in a worktree. The old "
                        "`scope: [execute]` meant execute-only isolation, which the new "
                        "single switch cannot express.\n"
                        "  Re-enable (isolates ALL stages) with: "
                        "harness-maker make . --worktree",
                        err=True,
                    )
        elif disk.rung == 0 and bool(answers.worktree.get("enabled")):
            # Nothing on disk at all + the preset wants isolation: this is the
            # original ADR-008 enablement path — flip only on a clean live-state
            # probe, else stay off and warn.
            sibling_bases = _load_sibling_dirs(existing_yaml, target)
            should_flip, warning = enablement_preflight(target, sibling_bases=sibling_bases)
            desired = bool(should_flip)
            if should_flip:
                typer.echo("migrated to the feature-branch worktree workflow (clean live-state)")
            elif warning is not None:
                typer.echo(warning, err=True)

    if effective and not desired:
        sibling_bases = _load_sibling_dirs(existing_yaml, target)
        may_disable, refusal = disable_preflight(target, sibling_bases=sibling_bases)
        if not may_disable:
            typer.echo(refusal or "refusing to disable worktree isolation", err=True)
            raise typer.Exit(code=1)

    return answers.model_copy(update={"worktree": {"enabled": desired}})


def _refuse_loop_disable_while_live(
    answers: InterviewAnswers, target: Path, existing_yaml: Path
) -> None:
    """SPEC-hm-light-lane-s2: a loop-off render drops Gate 0, execute Step 5 and verify Check 5,
    so turning the loop off under a live `/hm:loop` strands its `execute-<uuid>` worktree and
    finalize stash with no rendered way back — the class `disable_preflight` guards for the
    worktree flag. The rendered `loop.md` is what says the loop was on; residue is what says
    it is still running."""
    from harness_maker.worktree import _load_sibling_dirs, _old_model_residue_blockers

    if answers.loop.enabled or not (target / ".claude" / "commands" / "hm" / "loop.md").is_file():
        return
    blockers = _old_model_residue_blockers(target, "")
    for sib in _load_sibling_dirs(existing_yaml, target):
        blockers += _old_model_residue_blockers(sib, f" [sibling {sib.name}]")
    if blockers:
        typer.echo(
            "refusing to turn the loop off — in-flight loop work would be stranded: "
            f"{', '.join(blockers)}\nFinish or stop that /hm:loop first, then re-run. If no "
            "loop is running, the residue is stale: land or remove it, then re-run.",
            err=True,
        )
        raise typer.Exit(code=1)


def _ask_keep_legacy_isolation(legacy_on: bool) -> bool:
    """Interactive half of the ADR-006 `scope`-only branch.

    Deliberately a plain prompt, not `AskUserQuestion`: this runs inside the CLI,
    where stdin is the only channel (CLAUDE.md checkpoint #4). Defaults to keeping
    whatever the legacy block was doing — a migration should not change behavior by
    pressing Enter.
    """
    state = "on" if legacy_on else "off"
    answer = (
        _input_or_empty(
            f"Existing harness uses the retired `worktree.scope` key (isolation is {state} "
            "for /hm:execute only).\n"
            "  The replacement switch is all-stages-or-nothing. Keep isolation? "
            f"[{'Y/n' if legacy_on else 'y/N'}] "
        )
        .strip()
        .lower()
    )
    if not answer:
        return legacy_on
    return answer in {"y", "yes"}


def _build_autonomy_override(level: str, existing: object) -> object:
    """`--autonomy-level` sets only the level; every other field is kept from ``existing``,
    because `extra_deny` is an additive deny baseline a silent reset would subtract."""
    from harness_maker.models import ASK_LEVEL, OPERATIONAL_LEVELS, AutonomyConfig, normalize_level

    valid_levels = (*OPERATIONAL_LEVELS, ASK_LEVEL)
    normalized = str(normalize_level(level))
    if normalized not in valid_levels:
        typer.echo(
            f"--autonomy-level invalid: {level!r} (valid: {', '.join(valid_levels)})", err=True
        )
        raise typer.Exit(code=1)
    base = (
        existing
        if isinstance(existing, AutonomyConfig)
        else AutonomyConfig(level="gated", autopilot_persistent=False)
    )
    return base.model_copy(update={"level": normalized})


def _apply_dimension_overrides(
    answers: InterviewAnswers,
    *,
    preset_override: str | None,
    locale_override: str | None,
    strictness_override: str | None,
    targets_override: str | None,
    grade_threshold_override: str | None = None,
    domains_override: str | None = None,
    mechanical_checks_override: str | None = None,
    recommended_model_override: str | None = None,
    focus_override: str | None = None,
    wrapup_docs_override: str | None = None,
    comprehension_depth_override: str | None = None,
    worktree_override: bool | None = None,
    autonomy_level_override: str | None = None,
    world_model_name_override: str | None = None,
    world_model_handle_override: str | None = None,
) -> InterviewAnswers:
    """Apply per-dimension CLI overrides on top of the answers.

    Precedence: CLI flag > harness.yaml > preset default.

    Switching ``preset`` also re-derives the preset-coupled extras
    (``models`` / ``autoloop`` / ``memory`` / ``anti_rot`` / ``worktree`` /
    ``security`` / ``context_lint`` / default reviewer & skill enablement)
    so a Side→Production flip actually unlocks Production-only behaviour
    rather than leaving stale Side defaults around. Extended flags
    (grade_threshold, domains, etc.) are re-applied AFTER the rebuild.
    """
    from harness_maker.interview import _build_answers, _focus_to_additional_reviewers
    from harness_maker.models import REMOVED_CURSOR_TARGET, Preset, Target

    update: dict[str, object] = {}
    # PLAN-worktree-side-defaults ADR-002/007. Only the explicit flag is seeded here;
    # disk-vs-preset-default precedence is resolved by `_apply_worktree_enabled`, which
    # is the one place that can see the on-disk value. An earlier version tried to infer
    # "was this explicit?" by comparing against the current preset's default — a value
    # equal to the default is indistinguishable from a defaulted one, so an explicit
    # choice that happened to match was silently re-derived on a `--preset` switch.
    if worktree_override is not None:
        update["worktree"] = {"enabled": worktree_override}
    if locale_override:
        update["locale"] = locale_override
    if world_model_name_override is not None or world_model_handle_override is not None:
        update["world_model"] = _world_model_from_flags(
            answers,
            name_flag=world_model_name_override,
            handle_flag=world_model_handle_override,
            locale=locale_override or answers.locale,
        )
    if strictness_override:
        if strictness_override not in ("block", "warn"):
            typer.echo(f"--strictness invalid: {strictness_override} (block|warn)", err=True)
            raise typer.Exit(code=1)
        update["strictness"] = strictness_override
    if targets_override:
        raw = [t.strip() for t in targets_override.split(",") if t.strip()]
        if not raw:
            typer.echo("--targets must specify at least one target", err=True)
            raise typer.Exit(code=1)
        # The removed Cursor target is dropped, not refused: a script written for 0.62 must
        # still render. `_warn_removed_cursor_inputs` prints the one warning.
        raw = [t for t in raw if t != REMOVED_CURSOR_TARGET] or [Target.CLAUDE_CODE.value]
        try:
            parsed = [Target(t) for t in raw]
        except ValueError as e:
            valid = ", ".join(t.value for t in Target)
            typer.echo(
                f"--targets invalid: {targets_override!r} (valid: {valid})",
                err=True,
            )
            raise typer.Exit(code=1) from e
        seen: set[Target] = set()
        deduped: list[Target] = []
        for t in parsed:
            if t not in seen:
                seen.add(t)
                deduped.append(t)
        update["targets"] = deduped
    if grade_threshold_override:
        update["grade_threshold"] = grade_threshold_override
    if domains_override is not None:
        update["domains"] = [d.strip() for d in domains_override.split(",") if d.strip()]
    if mechanical_checks_override is not None:
        update["mechanical_checks"] = [
            c.strip() for c in mechanical_checks_override.split(";") if c.strip()
        ]
    if recommended_model_override:
        # Phase 3 mid-step: route the legacy CLI arg into the new canonical
        # field. Phase 5 formalizes the --recommended-model deprecation alias
        # to --default-model (ADR-012) with DeprecationWarning.
        # Phase 8 review security fix: model_copy(update=...) bypasses the
        # Pydantic field_validator on default_model — enforce the same safe
        # character set at the CLI boundary so injection payloads can't slip
        # through the kwarg path.
        from harness_maker.models import _MODEL_ID_PATTERN

        if not _MODEL_ID_PATTERN.fullmatch(recommended_model_override):
            typer.echo(
                f"[ERROR] --default-model / --recommended-model must match "
                f"[a-zA-Z0-9_.:-]+ (got {recommended_model_override!r})",
                err=True,
            )
            raise typer.Exit(code=1)
        update["default_model"] = recommended_model_override
    if wrapup_docs_override is not None:
        update["wrapup_docs"] = [d.strip() for d in wrapup_docs_override.split(";") if d.strip()]
    if autonomy_level_override is not None:
        update["autonomy"] = _build_autonomy_override(autonomy_level_override, answers.autonomy)
    # ADR-003/004. Unlike the READ path, an explicit flag is refused rather than
    # normalized: a flag is a deliberate act with a human present, so substituting a
    # different value would leave the user believing they set what they typed.
    effective_depth = _resolve_comprehension_depth(comprehension_depth_override, answers)
    # Gate on the ACTUAL switch, not on the flag's presence. The compensating path —
    # `_build_answers(comprehension_depth=…)` — sits inside `if new_preset != answers.preset`,
    # so suppressing the seed whenever `--preset` merely APPEARS left
    # `--preset Production --comprehension-depth deep` on an already-Production harness with
    # no carrier at all: exit 0, no diagnostic, old depth persisted. `commands/make.md`
    # dispatches `--preset "$PRESET"` unconditionally with the collected (usually unchanged)
    # value, so that is the ordinary path, not a corner. An invalid literal falls through as
    # "not switching" — it exits non-zero a few lines below, and suppressing the seed for a
    # value that never lands would only widen this same hole.
    _switching_preset = False
    if preset_override:
        try:
            _switching_preset = Preset(preset_override) != answers.preset
        except ValueError:
            _switching_preset = False
    if comprehension_depth_override is not None and not _switching_preset:
        # Only on the NON-preset-switch path. `update` is applied with `model_copy` AFTER
        # the `_build_answers` rebuild below, so seeding the whole OLD `interview` dict here
        # would win over the rebuilt one and re-import the previous preset's
        # `main_loop.max_rounds` into the new preset (Side ⇒ 5, Production ⇒ None) — which
        # `harness-yaml/*.j2` emits and `plan.md.j2` branches on ("up to 5 rounds" vs
        # "unlimited rounds"). On the preset-switch path the depth travels through
        # `_build_answers(comprehension_depth=…)` instead, which mutates only that key.
        interview = dict(answers.interview)
        interview["comprehension"] = {"depth": effective_depth}
        update["interview"] = interview

    if preset_override:
        try:
            new_preset = Preset(preset_override)
        except ValueError as e:
            typer.echo(f"--preset invalid: {preset_override}", err=True)
            raise typer.Exit(code=1) from e
        if new_preset != answers.preset:
            # Phase 6 note (REVIEW code P2): on a preset SWITCH the worktree dict is
            # rebuilt from the new preset's `_preset_extras` (NOT round-tripped from
            # disk), so the new default `feature_branch_workflow` lands present and
            # the make-time preflight is bypassed. Benign today: Side is
            # worktree-disabled (no old-model state to strand) and there is no third
            # worktree-enabled preset, so no reachable `false` opt-out is lost. If a
            # third worktree-enabled preset is added, route this path through the
            # round-trip strip + enablement_preflight, or it becomes a P1 opt-out loss.
            # `autonomy=` is NOT optional here. Omitting it lands on `_build_answers`'s bare
            # `AutonomyConfig()`, whose class default is now `auto_safe` /
            # `autopilot_persistent: True` (PLAN-harness-diet ADR-010) — so a preset switch
            # would REWRITE a harness.yaml that explicitly says `level: gated` /
            # `autopilot_persistent: false` (the documented off-switch) into persistent
            # auto-advance, and the SessionStart autoarm hook would then arm it every
            # session. `update` restores autonomy only when `--autonomy-level` /
            # `--autonomy-persistent` was passed, so without this the loss is silent.
            # Same class as the `feature_branch_workflow` hazard the note above records;
            # ADR-010's flip is what turned it from benign into an escalation.
            rebuilt = _build_answers(
                locale=answers.locale,
                targets=list(answers.targets),
                preset=new_preset,
                strictness=answers.strictness,
                consensus=answers.consensus,
                caching=answers.caching,
                autonomy=answers.autonomy,
                # `toolchains=` is NOT optional here, for the same reason `autonomy=` is not:
                # this rebuild takes a field allowlist, so any root field it does not name is
                # reset to its default. `update` restores it only when a flag explicitly
                # carried it — which no flag does — so without this line a `--preset` switch
                # silently drops the user's (or the seeder's) toolchains and the oracle falls
                # back to ADR-006's Python default with no diagnostic.
                toolchains=list(answers.toolchains),
                # `loop=` likewise: without it a `--preset` switch resets an existing
                # harness's loop to the fresh-install `False` and the orphan sweep then
                # deletes the loop commands (SPEC-loop-opt-in IRR-002).
                loop=answers.loop,
                # `world_model=` likewise: a reset would rename the router to the default
                # and the orphan sweep would delete the user's named one.
                world_model=answers.world_model,
                # `check=` likewise: a reset would drop the DRI's inert declaration
                # (SPEC-hm-check-docs-only-reuse IRR-001).
                check=answers.check,
                # `comprehension_depth=` is NOT optional here, for the same reason
                # `autonomy=` and `toolchains=` are not: this rebuild takes a field
                # allowlist, so `interview` is otherwise reset to the new preset's default
                # and a user who chose `depth: deep` is silently rewritten by an unrelated
                # `--preset` switch. `update` restores it only when the flag carried it.
                comprehension_depth=effective_depth,
            )
            # `reviewers` and `reviewers_fanout` likewise: both presets ship the same reviewer
            # lists, and a reset would turn a user's fan-out off and name no lens, so the
            # orphan sweep would delete the lens agents (SPEC-hm-overhaul-p1 D-9).
            result = rebuilt.model_copy(
                update={
                    "reviewers": {k: list(v) for k, v in answers.reviewers.items()},
                    "reviewers_fanout": answers.reviewers_fanout,
                    **update,
                }
            )
            if focus_override:
                additional = _focus_to_additional_reviewers(focus_override, new_preset)
                if additional:
                    enabled = list(result.reviewers["enabled"])
                    for r in additional:
                        if r not in enabled:
                            enabled.append(r)
                    result = result.model_copy(
                        update={"reviewers": {**result.reviewers, "enabled": enabled}}
                    )
            return result

    result = answers.model_copy(update=update) if update else answers
    if focus_override:
        effective_preset = Preset(preset_override) if preset_override else answers.preset
        additional = _focus_to_additional_reviewers(focus_override, effective_preset)
        if additional:
            enabled = list(result.reviewers["enabled"])
            for r in additional:
                if r not in enabled:
                    enabled.append(r)
            result = result.model_copy(
                update={"reviewers": {**result.reviewers, "enabled": enabled}}
            )
    return result


def _resolve_comprehension_depth(override: str | None, answers: InterviewAnswers) -> str:
    """CLI flag > harness.yaml > default, with the flag refused rather than normalized.

    ADR-004's fail-open belongs to the READ path, where a typo in a config file must not
    brick every command. A flag is different: it is typed deliberately with a human
    present, so silently substituting `standard` for `verbose` would leave the user
    believing they had set what they typed. Exit non-zero and name the valid set.
    """
    from harness_maker.models import COMPREHENSION_DEPTHS, DEFAULT_COMPREHENSION_DEPTH

    if override is not None:
        if override not in COMPREHENSION_DEPTHS:
            typer.echo(
                f"--comprehension-depth invalid: {override!r} "
                f"(valid: {', '.join(COMPREHENSION_DEPTHS)})",
                err=True,
            )
            raise typer.Exit(code=1)
        return override
    existing = answers.interview.get("comprehension")
    if isinstance(existing, dict):
        current = existing.get("depth")
        if isinstance(current, str) and current in COMPREHENSION_DEPTHS:
            return current
    return DEFAULT_COMPREHENSION_DEPTH


def _retire_stale_hooks_json(project_root: Path, blueprint: Blueprint) -> None:
    """Retire `.claude/hooks/hooks.json` ONLY when it is byte-pristine (ADR-005).

    The file is no longer rendered (Claude Code never read it), but a user may
    have hand-wired a hook that `_merge_hooks_json` folded into it on a prior
    `make --update` — that content is theirs. So delete it only when on-disk
    bytes EXACTLY equal what the current template renders (⇒ zero user content);
    otherwise preserve it and warn once so the hook can be migrated. This is the
    ONLY sanctioned deletion path for this file — the orphan sweep is guarded by
    `reconcile._SWEEP_NEVER_DELETE` and never touches it.
    """
    stale = project_root / ".claude" / "hooks" / "hooks.json"
    if not stale.is_file():
        return
    context = next(
        (fe.context for fe in blueprint.files if "harness_maker_src_path" in fe.context),
        None,
    )
    if context is None:
        # No shared render context to reconstruct the pristine bytes → fail-safe
        # preserve (never delete when we cannot prove the file is user-free).
        return
    try:
        pristine = render_stale_hooks_json_bytes(context)
    except (ValueError, OSError, TemplateError) as exc:
        typer.echo(
            f"WARN: kept stale .claude/hooks/hooks.json — could not render the "
            f"pristine template to compare ({exc}). Delete it manually once you "
            f"have migrated any hooks to .claude/settings.json.",
            err=True,
        )
        return
    try:
        on_disk = stale.read_bytes()
    except OSError:
        return
    # Accepted limitation (codex second-opinion, MEDIUM): read→unlink is not
    # atomic, so a concurrent writer between them could have the pristine bytes
    # deleted after being edited. Not mitigated: `make` is a single-threaded
    # local run and nothing else writes this dead file during it; the worst case
    # is deleting a file that became non-pristine within a microsecond window,
    # and the file is retired dead weight regardless. Locking is not worth it.
    if on_disk == pristine:
        stale.unlink()
        typer.echo(
            "  RETIRED: .claude/hooks/hooks.json (pristine; Claude Code never read it)",
        )
    else:
        # Content differs from the current pristine render. Two innocent causes
        # dominate over hand-wiring: the file was rendered by an OLDER template
        # (different hook set), or a version bump changed the template output.
        # So do not assert "hand-wired" — just flag it as non-pristine and leave
        # the decision to the user. Safe direction: never auto-delete on doubt.
        typer.echo(
            "WARN: kept .claude/hooks/hooks.json — its bytes differ from the current "
            "template (an older render, a version bump, or a hand-wired hook). Claude "
            "Code never reads this file; if it holds a real hook, migrate it to "
            ".claude/settings.json, then delete the file.",
            err=True,
        )


def _warn_removed_cursor_inputs(
    disk_yaml: dict[str, Any],
    targets_flag: str | None,
    answers: InterviewAnswers,
    project_root: Path,
) -> None:
    """One warning per `make` run for each removed-Cursor input (SPEC-hm-overhaul-p1 AC-002).

    Here and nowhere else: every parser already dropped the value silently, so stage-time
    readers never warn (IRR-006).
    """
    from harness_maker import cursor_retire

    if cursor_retire.target_requested(disk_yaml, targets_flag):
        had_mcp = (project_root / cursor_retire.CURSOR_MCP_JSON).is_file()
        typer.echo(
            cursor_retire.removed_warning(
                [t.value for t in answers.targets], had_cursor_mcp=had_mcp
            ),
            err=True,
        )
    for line in cursor_retire.agent_model_warnings(disk_yaml):
        typer.echo(line, err=True)


#: sha256 of every `.claude/intent.yaml` skeleton `make` ever wrote (the intent layer's
#: `SKELETON`, all revisions). SPEC-hm-diet retired the layer; only a byte-identical, untouched
#: skeleton is deleted, so a file the user filled in stays.
_INTENT_SKELETON_SHA256: frozenset[str] = frozenset(
    {
        "09002198d484863c84da8f6f6cf439451b38471fc50e8d8c3655543f5919408c",
        "7e836f59749baef2055d94e1556841a2c3166b1395003427f94eba669e2c7105",
        "7efae2ed6d74113213845646460004bccd441576158ac8302b94b8eae668384d",
        "c1976653d68eeb80a80d35a60b274553a01e5b7f07edbb6e1eb3d5582d8ac945",
        "e73b9166a1e41e042b64e9aaf5b75036dde20e01f09ff1b3045b9c7174529000",
        "f24e6005e45959b16a64a9c0026838855b550efa910b3211840cdac2dc22dbb9",
    }
)


def _retire_intent_skeleton(project_root: Path) -> None:
    """Delete `.claude/intent.yaml` when it is still the untouched skeleton `make` wrote."""
    path = project_root / ".claude" / "intent.yaml"
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return
    if digest in _INTENT_SKELETON_SHA256:
        path.unlink(missing_ok=True)
        typer.echo("retired .claude/intent.yaml (the untouched intent skeleton)")


def _retire_cursor_leftovers(project_root: Path, sweep_report: OrphanSweepReport) -> None:
    """Retire `.cursor/hooks.json` when pristine, then drop an emptied `.cursor/`.

    Runs after the orphan sweep, which already deleted the pristine `.mdc` and `mcp.json`
    and printed the KEPT line for edited ones; it never touches `hooks.json`.
    """
    from harness_maker import cursor_retire
    from harness_maker.reconcile import _load_render_manifest

    recorded = _load_render_manifest(project_root / ".claude").get(
        cursor_retire.CURSOR_HOOKS_JSON, set()
    )
    line = cursor_retire.retire_hooks_json(project_root, recorded)
    if line is not None:
        typer.echo(line, err=line.startswith("WARN"))
    if any(p.parts[:1] == (cursor_retire.CURSOR_DIR,) for p in sweep_report.deleted) or (
        line is not None and "RETIRED" in line
    ):
        cursor_retire.remove_empty_dirs(project_root)
    from harness_maker.git_disposition import tracked_cursor_deletions

    if tracked_cursor_deletions(project_root):
        typer.echo(
            "NOTE: retired .cursor/ files are still tracked by git; "
            "stage the deletions with `git add -u .cursor`.",
            err=True,
        )


def _world_model_from_flags(
    answers: InterviewAnswers,
    *,
    name_flag: str | None,
    handle_flag: str | None,
    locale: str,
) -> WorldModelConfig:
    """Resolve the world-model flags; an underivable name with no handle is refused, never
    silently defaulted, so `/maker` cannot end up describing someone else's name (ADR-006)."""
    name = name_flag if name_flag is not None else answers.world_model.name
    name = name.strip()
    err = world_model.name_error(name)
    if err is not None:
        typer.echo(f"ERROR: --world-model-name: {err}", err=True)
        raise typer.Exit(code=1)
    if handle_flag is not None:
        handle = handle_flag
    elif name_flag is not None:
        derived = world_model.derive_handle(name)
        if derived is None:
            typer.echo(
                f"ERROR: {i18n.t('world_model_handle_required', locale, name=name)}", err=True
            )
            raise typer.Exit(code=1)
        handle = derived
    else:
        handle = answers.world_model.handle
    rule = world_model.handle_error(handle)
    if rule is not None:
        typer.echo(
            f"ERROR: {i18n.t(f'world_model_handle_{rule}', locale, handle=handle)}", err=True
        )
        raise typer.Exit(code=1)
    return WorldModelConfig(name=name, handle=handle)


def _warn_world_model_handle_taken(target: Path, answers: InterviewAnswers) -> None:
    """Name the collision when the handle's skill dir already holds a user-owned skill.

    Reconcile keeps an un-provenanced file there (never overwritten), which means the router
    is NOT installed at `/<handle>` — say so instead of leaving the front door silently missing.
    """
    handle = answers.world_model.handle
    roots = [target / ".claude" / "skills"]
    if Target.CODEX in answers.targets:
        roots.append(target / ".agents" / "skills")
    for root in roots:
        path = root / handle / "SKILL.md"
        if not path.is_file():
            continue
        fm, _ = parse_frontmatter(path)
        if fm is None or fm.get("generated_by") != "harness-maker":
            typer.echo(
                "WARN: "
                + i18n.t(
                    "world_model_handle_taken",
                    answers.locale,
                    path=str(path.relative_to(target)),
                    handle=handle,
                ),
                err=True,
            )


def _check_existing_world_model_or_exit(existing_yaml: Path) -> None:
    """Refuse to render over a `world_model` block that WorldModelConfig rejects."""
    if not existing_yaml.is_file():
        return
    try:
        data = load_harness_yaml(existing_yaml)
    except Exception:  # noqa: BLE001 — unreadable files are the reuse path's concern
        return
    if not isinstance(data, dict):
        return
    if "check" in data:
        try:
            parse_check(data["check"])
        except CheckConfigError as e:
            typer.echo(f"ERROR: {e}. Fix or remove the `check` block in {existing_yaml}.", err=True)
            raise typer.Exit(code=1) from e
    if "world_model" not in data:
        return
    try:
        parse_world_model(data["world_model"])
    except WorldModelConfigError as e:
        typer.echo(
            f"ERROR: {e}. Fix or remove the `world_model` block in {existing_yaml}.", err=True
        )
        raise typer.Exit(code=1) from e


def _resolve_existing_loop_or_exit(existing_yaml: Path) -> bool | None:
    """`_resolve_existing_loop`, turning a malformed `loop` block into exit 1 (AC-011)."""
    try:
        return _resolve_existing_loop(existing_yaml)
    except LoopConfigError as e:
        typer.echo(f"ERROR: {e}. Fix or remove the `loop` block in {existing_yaml}.", err=True)
        raise typer.Exit(code=1) from e


def _resolve_existing_loop(existing_yaml: Path) -> bool | None:
    """The `loop.enabled` an existing harness.yaml carries; None when there is no file.

    An unreadable file keeps the loop on: this runs on the fallback path where
    `answers_from_harness_yaml` gave up, and that path must not silently remove a
    command the project may use. Only a malformed `loop` block itself raises.
    """
    if not existing_yaml.is_file():
        return None
    try:
        data = load_harness_yaml(existing_yaml)
    except (OSError, UnicodeError, yaml.YAMLError):
        return True
    return parse_loop(data["loop"]) if "loop" in data else True


def _emit_orphan_sweep_report(report: OrphanSweepReport) -> None:
    """Surface what the orphan-sweep did so the user can audit deletions.

    Deleted paths are listed inline (typically a handful of legacy commands);
    kept-with-classification entries point to the date-stamped observability
    log for follow-up review.
    """
    if report.deleted:
        typer.echo(f"  SWEEP: {len(report.deleted)} orphan(s) deleted (ours-clean):")
        for p in report.deleted:
            typer.echo(f"    - {p.as_posix()}")
    if report.kept:
        typer.echo(
            f"  SWEEP: {len(report.kept)} orphan(s) kept "
            f"(see .claude/observability/orphans-*.jsonl)",
        )


def _emit_reconcile_report(
    keep_count: int,
    merge_reports: dict[Path, MergeReport],
) -> None:
    """Surface what reconcile decided so the user knows their edits' fate."""
    if keep_count:
        typer.echo(
            f"  KEEP: {keep_count} file(s) preserved as-is "
            f"(no markers — won't receive new template content)",
        )
    for path, report in merge_reports.items():
        bits: list[str] = []
        if report.user_blocks_preserved:
            bits.append(
                f"preserved {len(report.user_blocks_preserved)} user block(s): "
                f"{', '.join(report.user_blocks_preserved)}",
            )
        if report.user_blocks_seeded:
            bits.append(
                f"seeded {len(report.user_blocks_seeded)} new block(s): "
                f"{', '.join(report.user_blocks_seeded)}",
            )
        if report.user_blocks_orphaned:
            bits.append(
                f"⚠ orphaned {len(report.user_blocks_orphaned)} block(s): "
                f"{', '.join(report.user_blocks_orphaned)}",
            )
        if report.orphan_outside_content:
            # Count + path + remediation only — never echo the dropped content
            # itself. The lines are user-controlled file fragments that may
            # contain secrets (API keys / tokens) or attacker-supplied prompt-
            # injection payloads; this string lands in Bash tool stdout and
            # therefore in the LLM's next-turn context. Open the file to see
            # what was dropped.
            bits.append(
                f"⚠ dropped {len(report.orphan_outside_content)} line(s) outside "
                f"@hm:user:* blocks — open the file, move content inside the "
                f"marker, re-run /hm:make --update",
            )
        if bits:
            typer.echo(f"  MERGE_BLOCK: {path} — {'; '.join(bits)}")


@app.command("remove")
def remove_cmd(
    target: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Project root to remove harness from.",
    ),
    remove_yaml: bool = typer.Option(
        False,
        "--remove-yaml",
        help="Also remove harness.yaml (default: keep).",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be removed; do not delete.",
    ),
) -> None:
    """Remove harness-maker generated files from a project."""
    import json

    target_dotclaude = target / ".claude"
    manifest_path = target_dotclaude / ".harness-manifest.json"

    if not manifest_path.exists():
        typer.echo(
            "No .harness-manifest.json found — cannot determine managed files.",
            err=True,
        )
        raise typer.Exit(code=1)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    file_list: list[str] = manifest.get("files", [])

    removed: list[str] = []
    skipped: list[str] = []
    project_root = target.resolve()

    for rel in file_list:
        fpath = _resolve_manifest_file(target_dotclaude, rel)
        if fpath is None:
            skipped.append(rel)
            continue

        if fpath == (target_dotclaude / "harness.yaml").resolve() and not remove_yaml:
            continue

        if not fpath.exists():
            continue

        if _has_user_block(fpath):
            skipped.append(rel)
            continue

        if dry_run:
            removed.append(rel)
        else:
            fpath.unlink()
            removed.append(rel)
            _rmdir_if_empty(fpath.parent, stop=project_root)

    if not dry_run:
        manifest_path.unlink(missing_ok=True)
        _rmdir_if_empty(manifest_path.parent)

    action = "Would remove" if dry_run else "Removed"
    typer.echo(f"{action} {len(removed)} file(s), skipped {len(skipped)} (user blocks)")
    if skipped:
        for s in skipped:
            typer.echo(f"  skipped (user block): .claude/{s}")
    if removed and dry_run:
        for r in removed:
            typer.echo(f"  {r}")


def _has_user_block(fpath: Path) -> bool:
    """Return True only when a user block contains real user content."""
    try:
        content = fpath.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    lines = content.splitlines()
    in_block = False
    block_has_content = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("<!-- @hm:user:"):
            in_block = True
            block_has_content = False
            continue
        if stripped.startswith("<!-- @hm:/user:"):
            if block_has_content:
                return True
            in_block = False
            block_has_content = False
            continue
        if in_block and stripped and not (stripped.startswith("<!--") and stripped.endswith("-->")):
            block_has_content = True
    return False


def _resolve_manifest_file(target_dotclaude: Path, rel: str) -> Path | None:
    """Resolve old and current manifest entries without escaping the project."""
    project_root = target_dotclaude.parent.resolve()
    raw = Path(rel)
    if raw.is_absolute():
        candidate = raw
    elif (raw.parts and raw.parts[0] in {".claude", ".cursor", ".codex", ".agents"}) or (
        raw.name in {"CLAUDE.md", "AGENTS.md"} and len(raw.parts) == 1
    ):
        candidate = project_root / raw
    else:
        # Backward compatibility with pre-0.9.5 manifests whose entries were
        # relative to .claude, e.g. "commands/hm/execute.md".
        candidate = target_dotclaude / raw
    try:
        resolved = candidate.resolve()
    except OSError:
        resolved = candidate.absolute()
    try:
        resolved.relative_to(project_root)
    except ValueError:
        return None
    return resolved


def _rmdir_if_empty(d: Path, *, stop: Path | None = None) -> None:
    """Remove empty directories up to the project root or .claude boundary."""
    stop = stop.resolve() if stop is not None else None
    try:
        while d.name and d.name != ".claude":
            if stop is not None and d.resolve() == stop:
                break
            if d.exists() and not any(d.iterdir()):
                d.rmdir()
                d = d.parent
            else:
                break
    except OSError:
        pass


@app.command("profile")
def profile_cmd(
    target: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Project root to profile.",
    ),
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Output as JSON (one line).",
    ),
) -> None:
    """Inspect project and output detected profile signals."""
    p = profile(target)
    if json_output:
        typer.echo(p.model_dump_json())
    else:
        typer.echo(f"stack: {', '.join(p.stack)}")
        typer.echo(f"scale: {p.scale}")
        typer.echo(f"lifecycle: {p.lifecycle}")
        typer.echo(f"existing_dotclaude: {p.existing_dotclaude}")
        typer.echo(f"spec_only: {p.spec_only}")
        typer.echo(f"vault_member: {p.vault_member}")
        if p.detected_checks:
            typer.echo(f"detected_checks: {', '.join(p.detected_checks)}")
        else:
            typer.echo("detected_checks: (none)")


@app.command("detect-tools")
def detect_tools_cmd(
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Output as JSON (one line).",
    ),
) -> None:
    """Report which optional external CLIs are on PATH (never cached).

    Consumed by the fresh-install flow so it can OFFER a detected second-opinion model
    rather than only warning after the user already picked one.
    """
    from harness_maker.tool_detect import _BINARIES, INSTALLED_MEANS, detect_tools

    found = detect_tools()
    if json_output:
        typer.echo(json.dumps(found, separators=(",", ":")))
        return
    for key, state in found.items():
        mark = "yes" if state["installed"] else "no "
        typer.echo(f"{key} ({_BINARIES[key]}): {mark}")
    typer.echo(f"note: 'yes' means {INSTALLED_MEANS}.")


@app.command("verify", hidden=True)
def verify_stage_cmd(
    target: Path = typer.Argument(  # noqa: B008
        default_factory=Path.cwd,
        help="Project root (the directory containing .claude/). Defaults to cwd.",
    ),
    prior_dashboard: Path | None = typer.Option(  # noqa: B008
        None,
        "--prior-dashboard",
        help=(
            "Path to the prior dashboard.md snapshot (Check 3 baseline). "
            "When omitted, Check 3 emits a no-baseline PASS — the slash "
            "command should pre-stage the snapshot from the start of the "
            "work unit when a delta gate is wanted."
        ),
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Treat FAIL as PASS for the exit code. --reason required.",
    ),
    reason: str | None = typer.Option(
        None,
        "--reason",
        help="Required when --force is set. Logged in the JSONL record.",
    ),
) -> None:
    """Retired in 0.64.0; use `hm check`. CI/automation wrapper for the old verify stage.

    Runs the **machine-checkable subset** of the 5-check protocol — Check 3
    (structural delta). Checks 1, 2, 4, 5 are prompt-driven and are emitted
    as ``SKIPPED`` records. ADR-002 / ADR-004 semantics: missing baseline =
    no-baseline PASS with an explicit ``reason`` field. ``personalization``
    is intentionally never read here.

    ADR-0007 (2026-05-22) removed the former Check 4 (external_risks_pending)
    when the external_risks layer itself was removed. Remaining check IDs
    renumber 1-5 (no gap).

    The full 5-check protocol still lives in the verify-stage slash command
    template (templates/stages/verify.md.j2); this CLI is a thin wrapper for
    CI pipelines and the e2e harness.
    """
    from harness_maker.observability.dashboard import parse_dashboard

    target = target.resolve()
    dotclaude = target / ".claude"
    obs = dotclaude / "observability"
    current_dashboard = obs / "dashboard.md"

    # ── Check 3 ─────────────────────────────────────────────────────────
    check3 = _verify_structural_check(current_dashboard, prior_dashboard, parse_dashboard)

    checks: list[dict[str, Any]] = [
        {"id": 1, "name": "plan_spec_satisfaction", "result": "SKIPPED"},
        {"id": 2, "name": "regression_smoke", "result": "SKIPPED"},
        check3,
        {"id": 4, "name": "security_high", "result": "SKIPPED"},
        {"id": 5, "name": "worktree_merge", "result": "SKIPPED"},
    ]
    failing = [c for c in checks if c["result"] == "FAIL"]
    overall_fail = bool(failing)
    if overall_fail and force and not reason:
        typer.echo("--force requires --reason=<text>", err=True)
        raise typer.Exit(code=2)

    result = "FAIL" if overall_fail else "PASS"
    record = {
        "timestamp": _verify_timestamp(),
        "stage": "verify",
        "result": result,
        "checks": checks,
        "force_override": bool(force and overall_fail),
        "override_reason": reason if (force and overall_fail) else None,
    }
    _write_verify_jsonl(obs, record)
    _emit_verify_text(checks, result, force_override=bool(force and overall_fail), reason=reason)
    if overall_fail and not force:
        raise typer.Exit(code=1)


def _verify_timestamp() -> str:
    """Deterministic-friendly timestamp source for tests via env override."""
    from datetime import UTC, datetime  # noqa: PLC0415

    pinned = os.environ.get("HARNESS_MAKER_VERIFY_TIMESTAMP")
    if pinned:
        return pinned
    return datetime.now(UTC).isoformat()


def _verify_structural_check(
    current_path: Path,
    prior_path: Path | None,
    parser: Any,
) -> dict[str, Any]:
    """Compute Check 3 (structural delta) per ADR-002 / ADR-004."""
    current = parser(current_path) if current_path.is_file() else None
    prior = parser(prior_path) if (prior_path is not None and prior_path.is_file()) else None
    current_score = (
        current["structural"]["score"]
        if current is not None and isinstance(current["structural"]["score"], int)
        else None
    )
    prior_score = (
        prior["structural"]["score"]
        if prior is not None and isinstance(prior["structural"]["score"], int)
        else None
    )
    # No-baseline branches: either current OR prior missing/unparseable.
    if current is None:
        cause = (
            "dashboard.md missing"
            if not current_path.is_file()
            else "pre-0.13.0 schema or unparseable"
        )
        return {
            "id": 3,
            "name": "structural_delta",
            "result": "PASS",
            "delta": None,
            "prior": prior_score,
            "current": None,
            "reason": f"no-baseline: {cause}",
        }
    if prior_path is None:
        return {
            "id": 3,
            "name": "structural_delta",
            "result": "PASS",
            "delta": None,
            "prior": None,
            "current": current_score,
            "reason": "no-baseline: prior dashboard not provided",
        }
    if prior is None or prior_score is None:
        cause = (
            "prior dashboard.md missing"
            if not prior_path.is_file()
            else "prior pre-0.13.0 schema or unparseable"
        )
        return {
            "id": 3,
            "name": "structural_delta",
            "result": "PASS",
            "delta": None,
            "prior": None,
            "current": current_score,
            "reason": f"no-baseline: {cause}",
        }
    if current_score is None:
        return {
            "id": 3,
            "name": "structural_delta",
            "result": "PASS",
            "delta": None,
            "prior": prior_score,
            "current": None,
            "reason": "no-baseline: current structural score missing",
        }
    delta = current_score - prior_score
    return {
        "id": 3,
        "name": "structural_delta",
        "result": "FAIL" if delta < -5 else "PASS",
        "delta": delta,
        "prior": prior_score,
        "current": current_score,
        "reason": None,
    }


def _write_verify_jsonl(obs_dir: Path, record: dict[str, Any]) -> None:
    """Append the verify record to ``verify-<YYYY-MM-DD>.jsonl``.

    Atomic append per the io_utils contract — concurrent runs cannot
    interleave lines.
    """
    from datetime import UTC, datetime  # noqa: PLC0415

    from harness_maker.io_utils import atomic_append  # noqa: PLC0415

    pinned = os.environ.get("HARNESS_MAKER_VERIFY_TIMESTAMP")
    if pinned and "T" in pinned:
        # Best-effort date derivation from the pinned timestamp.
        date_str = pinned.split("T", 1)[0]
    else:
        date_str = datetime.now(UTC).date().isoformat()
    obs_dir.mkdir(parents=True, exist_ok=True)
    out_path = obs_dir / f"verify-{date_str}.jsonl"
    try:
        atomic_append(out_path, json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as exc:
        typer.echo(f"[verify] record not written: {exc}", err=True)


def _emit_verify_text(
    checks: list[dict[str, Any]],
    result: str,
    *,
    force_override: bool,
    reason: str | None,
) -> None:
    """Human-readable verify summary on stdout."""
    typer.echo("=== /hm:verify ===\n")
    total = len(checks)
    for c in checks:
        cid = c["id"]
        name = c["name"]
        outcome = c["result"]
        extra = ""
        if name == "structural_delta" and outcome != "SKIPPED":
            prior = c.get("prior")
            current = c.get("current")
            delta = c.get("delta")
            if delta is not None:
                extra = f"  (structural {prior} -> {current}, delta {delta:+d})"
            elif c.get("reason"):
                extra = f"  ({c['reason']})"
        typer.echo(f"[{cid}/{total}] {name:30s} {outcome}{extra}")
    typer.echo("")
    typer.echo(f"RESULT: {result}")
    if force_override:
        typer.echo(f"FORCE OVERRIDE: --reason={reason!r}")


verify_stage = verify_stage_cmd


@app.command(hidden=True)
def _version() -> None:
    """Print version (hidden command, forces multi-command mode)."""
    from harness_maker import __version__

    typer.echo(__version__)


def main() -> None:
    """Run the typer app."""
    app()


if __name__ == "__main__":
    main()
