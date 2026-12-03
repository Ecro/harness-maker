"""Phase 5 tests: Codex hooks.json template (permission_gate retired by SPEC-hm-diet).

RED before Phase 5 implementation:
- templates/codex/hooks.json.j2 does not yet exist
- permission_gate.main() has no PermissionRequest output branch
- _codex_target_files() does not yet include .codex/hooks.json

GREEN after Phase 5:
- hooks.json.j2 renders valid JSON with PermissionRequest (Stop(flush_session) until
  SPEC-opus55-stale-cuts retired it)
- permission_gate handles PermissionRequest stdin → Codex hookSpecificOutput
- PreToolUse path unchanged (regression guard)
- _codex_target_files() includes .codex/hooks.json
"""

from __future__ import annotations

import json

from harness_maker.render import _make_env
from harness_maker.synthesize import _codex_target_files

_BASE_CONFIG = {
    "preset": "Production",
    "dev_mode": "task-driven",
    "default_workflow": "exec-rev-wrap",
    "caching": "agent-aware",
    "reviewers": {"verbosity": "standard"},
    "project": {"domains": []},
    "work_docs": {"dir": "work-docs/"},
    "spec": {"dir": "specs/"},
    "mcp_servers": {},
}

_HARNESS_MAKER_PATH = "/fake/path/harness-maker"


# ── hooks.json.j2 ─────────────────────────────────────────────────────────────


def test_codex_hooks_json_renders_valid_json() -> None:
    """templates/codex/hooks.json.j2 must render parse-able JSON."""
    env = _make_env()
    tpl = env.get_template("codex/hooks.json.j2")
    rendered = tpl.render(
        config=_BASE_CONFIG,
        preset="Production",
        harness_maker_src_path=_HARNESS_MAKER_PATH,
    )
    json.loads(rendered)


def test_codex_hooks_json_has_no_stop_event() -> None:
    """Stop held loop_gate (retired, SPEC-retired-wiring) and flush_session
    (retired, SPEC-opus55-stale-cuts); the key leaves rather than render an empty list."""
    env = _make_env()
    tpl = env.get_template("codex/hooks.json.j2")
    rendered = tpl.render(
        config=_BASE_CONFIG,
        preset="Production",
        harness_maker_src_path=_HARNESS_MAKER_PATH,
    )
    hooks = json.loads(rendered).get("hooks", {})
    assert "Stop" not in hooks
    assert all(hooks.values()), "an event with no hook group"
    assert "loop_gate" not in rendered
    assert "flush_session" not in rendered


def test_codex_hooks_json_no_worktree_gate() -> None:
    """Codex hooks.json must NOT contain worktree_gate (ADR-005: omitted)."""
    env = _make_env()
    tpl = env.get_template("codex/hooks.json.j2")
    rendered = tpl.render(
        config=_BASE_CONFIG,
        preset="Production",
        harness_maker_src_path=_HARNESS_MAKER_PATH,
    )
    assert "worktree_gate" not in rendered, (
        "Codex hooks.json must not include worktree_gate (ADR-005)"
    )


# ── synthesize: _codex_target_files wiring ────────────────────────────────────


def test_codex_target_files_includes_hooks_json() -> None:
    """_codex_target_files() must include .codex/hooks.json entry after Phase 5."""
    specs = _codex_target_files()
    out_paths = [out for _, out, _ in specs]
    assert ".codex/hooks.json" in out_paths
