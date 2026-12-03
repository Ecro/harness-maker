"""End-to-end acceptance for the onboarding paths (PLAN-onboarding-interview-ux Phase 7).

Every arm below drives the REAL CLI against a REAL temporary project and reads the resulting
`harness.yaml`. That boundary is the point: the unit tests prove the flag parsers work and
the render tests prove the prose says the right thing, but neither proves that answering the
fresh-install question actually lands the axis in the file the harness reads afterwards.

Scenarios 1-3 (does an LLM ask exactly one question when a CLI is detected, and none when it
is not) cannot be settled here — they are the model executing prose. `tests/manual/
ONBOARDING_ACCEPTANCE.md` owns those, and this file's docstring is the pointer to it.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from harness_maker.cli import app
from harness_maker.io_utils import load_harness_yaml

runner = CliRunner()


def _project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (root / "pyproject.toml").write_text("[project]\nname='p'\nversion='0'\n", encoding="utf-8")
    return root


def _make(root: Path, *flags: str) -> None:
    result = runner.invoke(app, ["make", str(root), "--autoloop", *flags])
    assert result.exit_code == 0, result.output


def _config(root: Path) -> dict[str, object]:
    return load_harness_yaml(root / ".claude" / "harness.yaml")


def _fake_which(present: set[str]) -> object:
    def _which(cmd: str) -> str | None:
        return f"/usr/bin/{cmd}" if cmd in present else None

    return _which


# ── Scenario 6 — detect-tools degrades rather than gating ──────────────────────


def test_detect_tools_reports_absence_rather_than_failing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nothing installed is a normal answer, not an error.

    If this ever exits non-zero, the fresh-install flow acquires a failure mode in the one
    place a first-time user is least equipped to diagnose.
    """
    monkeypatch.setattr(shutil, "which", _fake_which(set()))
    result = runner.invoke(app, ["detect-tools", "--json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert all(v == {"installed": False} for v in payload.values()), payload


# ── Scenario 4 — make's flags round-trip (SPEC-hm-diet retired the second-opinion axis) ──


def test_configure_can_change_autonomy_and_locale(tmp_path: Path) -> None:
    root = _project(tmp_path)
    _make(root)
    _make(root, "--autonomy-level", "auto_safe", "--locale", "ko")
    cfg = _config(root)
    assert cfg["autonomy"]["level"] == "auto_safe"  # type: ignore[index]
    assert cfg["locale"] == "ko"
