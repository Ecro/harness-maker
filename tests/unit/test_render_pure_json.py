"""Tests for the _is_schemas_json predicate + dispatch routing.

Phase 1 of PLAN-codex-second-llm-integration. ADR-008 P-W3 correction:
_render_pure_json is NOT new (exists at render.py:512); the new code is the
_is_schemas_json predicate + the dispatch wire-up routing .claude/schemas/*.json
to the existing _render_pure_json renderer.
"""

from __future__ import annotations

from pathlib import Path

from harness_maker.models import FileEntry
from harness_maker.render import _is_schemas_json


def test_is_schemas_json_predicate_matches_dot_claude_schemas() -> None:
    fe = FileEntry(
        path=Path("schemas/second-opinion-finding.schema.json"),
        template="schemas/second-opinion-finding.schema.json",
    )
    assert _is_schemas_json(fe) is True


def test_is_schemas_json_predicate_excludes_other_json_paths() -> None:
    for path in [
        "hooks/hooks.json",
        ".cursor/mcp.json",
        ".codex/hooks.json",
        "settings.json",
    ]:
        fe = FileEntry(path=Path(path), template=path)
        assert _is_schemas_json(fe) is False, f"unexpected match for {path}"


def test_is_schemas_json_predicate_excludes_non_json_under_schemas() -> None:
    fe = FileEntry(path=Path("schemas/README.md"), template="schemas/README.md")
    assert _is_schemas_json(fe) is False
