"""Rendered .claude/schemas/*.json must REPLACE on re-render, never KEEP.

Pure-JSON schema files carry no provenance frontmatter (ADR-008 of
PLAN-codex-second-llm-integration), so the generic no-frontmatter branch would
KEEP them forever — a fixed rendered schema never reaches existing installs on
`/hm:make --update`. PLAN-reconcile-schemas-always-replace ADR-001 forces
REPLACE for this zero-user-content machine artifact.
"""

from __future__ import annotations

from pathlib import Path

from harness_maker.models import Blueprint, FileEntry, HarnessConfig, ReconcileDecision
from harness_maker.reconcile import reconcile
from harness_maker.render import (
    _is_schemas_json,
)

_SCHEMA_REL = "schemas/second-opinion-finding.schema.json"
_SCHEMA_TEMPLATE = "schemas/second-opinion-finding.schema.json"

# The pre-0.28.7 broken shape: confidence/file/line/evidence NOT in required.
_STALE_SCHEMA = (
    '{\n  "type": "object",\n  "additionalProperties": false,\n'
    '  "required": ["findings", "summary"],\n'
    '  "properties": {"summary": {"type": "string"}, "confidence": {"type": "number"}}\n}\n'
)


def _bp_with_schema() -> Blueprint:
    return Blueprint(
        config=HarnessConfig(),
        files=[FileEntry(path=Path(_SCHEMA_REL), template=_SCHEMA_TEMPLATE)],
    )


def test_reconcile_stale_schema_returns_replace(tmp_path: Path) -> None:
    """An existing frontmatter-less schema must reconcile to REPLACE, not KEEP."""
    schema_path = tmp_path / _SCHEMA_REL
    schema_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path.write_text(_STALE_SCHEMA, encoding="utf-8")

    conflicts = reconcile(tmp_path, _bp_with_schema())

    assert len(conflicts) == 1
    assert conflicts[0].decision == ReconcileDecision.REPLACE
    assert conflicts[0].reason == "schema-always-replace"


def test_reconcile_schema_fresh_install_returns_both(tmp_path: Path) -> None:
    """No existing schema on disk → BOTH (new-only); fresh install path unaffected."""
    conflicts = reconcile(tmp_path, _bp_with_schema())
    assert conflicts[0].decision == ReconcileDecision.BOTH
    assert conflicts[0].reason == "new-only"


def test_reconcile_schema_branch_scoped_to_json_under_schemas(tmp_path: Path) -> None:
    """REPLACE fires only for schemas/*.json — not non-json under schemas/, nor json elsewhere.

    Both negatives are frontmatter-less, so they must fall through to the
    generic no-frontmatter KEEP — proving the new branch is scoped exactly to
    render._is_schemas_json (the SHARED predicate, no second hand-rolled check).
    """
    # non-json under schemas/ → KEEP
    (tmp_path / "schemas").mkdir(parents=True, exist_ok=True)
    (tmp_path / "schemas" / "README.md").write_text("plain, no frontmatter\n", encoding="utf-8")
    # json OUTSIDE schemas/ → KEEP
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "foo.json").write_text('{"x": 1}\n', encoding="utf-8")

    bp = Blueprint(
        config=HarnessConfig(),
        files=[
            FileEntry(path=Path("schemas/README.md"), template="schemas/README.md"),
            FileEntry(path=Path("data/foo.json"), template="data/foo.json"),
        ],
    )
    by_path = {c.path: c for c in reconcile(tmp_path, bp)}
    assert by_path[Path("schemas/README.md")].decision == ReconcileDecision.KEEP
    assert by_path[Path("data/foo.json")].decision == ReconcileDecision.KEEP
    # sanity: the shared predicate agrees with this scoping
    assert _is_schemas_json(FileEntry(path=Path(_SCHEMA_REL), template="x")) is True
    assert _is_schemas_json(FileEntry(path=Path("schemas/README.md"), template="x")) is False
    assert _is_schemas_json(FileEntry(path=Path("data/foo.json"), template="x")) is False
