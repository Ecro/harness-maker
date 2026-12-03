"""SessionStart drift hook — surface stale-harness reminder via Claude.

Why: `/plugin update` refreshes the plugin's own commands/CLI but does NOT
re-render the user's `.claude/` (templates were rendered at the previous
harness-maker version). Users routinely forget to run `/hm:make` after a
plugin bump, so the rendered harness drifts behind the running plugin code.

This hook fires on SessionStart, reads the project's
`.claude/harness.yaml`, and if its stamped `harness_maker_version`
differs from the running plugin's `__version__`, emits a one-line
reminder via the SessionStart `additionalContext` channel. Silent
when no harness exists or no drift detected.

User-visibility note: Claude Code's SessionStart hook has NO user-visible
output field — both ``additionalContext`` and ``systemMessage`` feed
Claude's context only (per official docs at code.claude.com/docs/en/hooks,
2026-05-13 verification). The earlier 0.11.3 attempt to split into a
"user-facing systemMessage" was based on a misreading of the spec.
Instead, the context message is now phrased as an explicit instruction to
Claude to surface the drift to the user in its first response — that's
the only mechanism that actually reaches the user through this hook.
"""

from __future__ import annotations

import functools
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

# ──────────────────────────────────────────────────────────────────────────────
# Version-drift detection — self-contained in this hook (the original
# ``harness_maker.relevance`` module that previously housed related helpers
# was removed in 0.22.3 per ADR-0007 alongside the external_risks layer).
# ──────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class VersionDrift:
    """Mismatch between a project's stamped harness_maker_version and the
    latest-installed harness-maker package. Direction is from the project's
    perspective: ``upgrade`` = newer package available, ``downgrade`` = package
    is older than what stamped the project (rare, usually a rollback).

    Field naming (REVIEW M2, 2026-05-08): ``stamped`` is the version baked
    into ``harness.yaml`` at last render; ``current`` is the latest plugin
    cached on disk. Older codebases used ``installed`` for the stamped value,
    which read as the opposite semantic to most readers.
    """

    stamped: str  # the version stamped in harness.yaml frontmatter
    current: str  # newest available = max(running __version__, highest cached)
    direction: Literal["upgrade", "downgrade"]


_CACHE_TOPK = 10
"""Cap _scan_plugin_cache_versions to the top-K most recent semver-parseable
entries to bound worst-case scan cost on long-lived installs where every
``/plugin update`` adds a directory and Claude Code does not prune them
(REVIEW M9, 2026-05-08)."""


def _parse_semver(v: str) -> tuple[int, int, int] | None:
    parts = v.split(".")
    if len(parts) != 3:
        return None
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def _scan_plugin_cache_versions() -> list[str]:
    """Return up to ``_CACHE_TOPK`` highest-semver harness-maker versions cached
    under any marketplace at ``~/.claude/plugins/cache/<marketplace>/harness-maker/``.

    Why glob every marketplace: the cache is keyed by the *marketplace name*
    the user registered the plugin under — ``harness-maker`` for the published
    marketplace, ``harness-maker-local`` for a local dev checkout, etc. A
    previous version hardcoded the ``harness-maker-local`` name and so read a
    stale sibling marketplace whose newest cached build (0.26.4) was older than
    the active install (0.26.7), reporting a phantom "downgrade". Scanning every
    marketplace dir that holds a ``harness-maker/`` plugin subtree fixes this
    regardless of the registration name.
    """
    cache_root = Path.home() / ".claude" / "plugins" / "cache"
    names: set[str] = set()
    try:
        if not cache_root.is_dir():
            return []
        for marketplace in cache_root.iterdir():
            plugin_dir = marketplace / "harness-maker"
            try:
                if not plugin_dir.is_dir():
                    continue
                names.update(d.name for d in plugin_dir.iterdir() if d.is_dir())
            except OSError:
                continue
    except OSError:
        return []
    parsed = [(_parse_semver(n), n) for n in names]
    parsed.sort(key=lambda x: (x[0] is not None, x[0] or (0, 0, 0)), reverse=True)
    return [name for _p, name in parsed[:_CACHE_TOPK]]


@functools.cache
def latest_installed_version() -> str:
    """Resolve the newest harness-maker version available to this session.

    Defined as the maximum (by semver) of the running plugin code's
    ``__version__`` and every version cached on disk across all marketplaces.
    The running version is a *floor*: "latest available" can never be older
    than the code executing this hook. Without that floor, a session running a
    source/editable build ahead of the published marketplace cache (the common
    case in the harness-maker dev repo itself) would report a phantom
    "downgrade" against a freshly-rendered harness. Memoized for the process
    lifetime of the hook (cheap-startup rule, validator C3).
    """
    from harness_maker import __version__

    pairs: list[tuple[tuple[int, int, int], str]] = []
    running = _parse_semver(__version__)
    if running is not None:
        pairs.append((running, __version__))
    for raw in _scan_plugin_cache_versions():
        parsed = _parse_semver(raw)
        if parsed is not None:
            pairs.append((parsed, raw))
    if not pairs:
        return __version__
    pairs.sort(key=lambda x: x[0], reverse=True)
    return pairs[0][1]


def _drift_direction(stamped: str, current: str) -> Literal["upgrade", "downgrade"]:
    """Semver-aware comparison with lexical fallback for unparseable tags."""
    pa = _parse_semver(stamped)
    pb = _parse_semver(current)
    if pa is not None and pb is not None:
        return "upgrade" if pa < pb else "downgrade"
    return "upgrade" if stamped < current else "downgrade"


def detect_version_drift(project_dir: Path) -> VersionDrift | None:
    """Return drift info or None when no drift / harness.yaml unreadable.

    Reads ``<project_dir>/.claude/harness.yaml`` frontmatter for
    ``harness_maker_version`` and compares against
    ``latest_installed_version()``. Missing file, missing frontmatter,
    missing key, or matching versions all return None.
    """
    harness_yaml = project_dir / ".claude" / "harness.yaml"
    if not harness_yaml.exists():
        return None
    try:
        text = harness_yaml.read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    try:
        fm = yaml.safe_load(text[4:end])
    except yaml.YAMLError:
        return None
    if not isinstance(fm, dict):
        return None
    stamped = fm.get("harness_maker_version")
    if not isinstance(stamped, str) or not stamped:
        return None
    current = latest_installed_version()
    if stamped == current:
        return None
    direction = _drift_direction(stamped, current)
    return VersionDrift(stamped=stamped, current=current, direction=direction)


def _format_context(stamped: str, current: str, direction: str) -> str:
    """Imperative instruction so Claude surfaces the drift to the user.

    ``additionalContext`` is consumed by the model, not displayed to the user.
    The only way a user sees the drift notice is if Claude *chooses* to mention
    it. Descriptive prose ("drift detected: ...") was too easy to ignore.
    Imperative framing ("Tell the user...") raises surface-rate to near 100%.
    """
    if direction == "upgrade":
        return (
            "[harness-maker drift — TELL THE USER NOW, before answering anything else] "
            f"The project's `.claude/` was rendered with harness-maker {stamped}, "
            f"but the installed plugin is now {current}. Tell the user in your next "
            "response that they should run `/hm:make --update` for a silent re-render, "
            "or `/harness-maker:make` for a full interactive run. Surface this at "
            "the top of your reply; do not bury it after other content."
        )
    return (
        "[harness-maker drift — TELL THE USER NOW, before answering anything else] "
        f"The project's `.claude/` was rendered with harness-maker {stamped}, "
        f"but the installed plugin is now {current} — a downgrade (plugin older "
        "than the stamped version). Tell the user in your next response to verify "
        "intent before running `/harness-maker:make`; this is unusual and may "
        "indicate an accidental rollback."
    )


def _heal_text(cwd: Path, plugin_root: str | None) -> str | None:
    """Repair hook refs a plugin update pruned (SPEC-stale-install-recovery).

    Only the plugin-bundled hook passes `plugin_root`; it alone runs from a path a plugin
    update cannot prune, so it is the one place a repair can be carried.
    """
    from harness_maker import stale_ref_heal

    return stale_ref_heal.describe(stale_ref_heal.heal_project(cwd, plugin_root=plugin_root))


def run(cwd: Path | None = None, plugin_root: str | None = None) -> int:
    if cwd is None:
        cwd = Path.cwd()

    # A heal failure must never starve the drift notice.
    import contextlib

    healed: str | None = None
    with contextlib.suppress(Exception):
        healed = _heal_text(cwd, plugin_root)

    drift = detect_version_drift(cwd)

    if drift is None and healed is None:
        return 0

    hook_output: dict[str, Any] = {"hookEventName": "SessionStart"}
    additional_parts: list[str] = [healed] if healed else []
    payload: dict[str, Any] = {}
    if drift is not None:
        additional_parts.append(_format_context(drift.stamped, drift.current, drift.direction))
    hook_output["additionalContext"] = "\n\n".join(additional_parts)

    payload["hookSpecificOutput"] = hook_output
    sys.stdout.write(json.dumps(payload))
    return 0


def main() -> int:
    import argparse
    import os

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--plugin-root")
    args, _ = parser.parse_known_args()
    return run(plugin_root=args.plugin_root or os.environ.get("CLAUDE_PLUGIN_ROOT"))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
