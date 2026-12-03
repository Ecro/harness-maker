"""SPEC-hm-diet: the removed modules, make options and CLI subcommands are gone."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REMOVED_MODULES = (
    "autopilot",
    "autopilot_caps",
    "autopilot_ledger",
    "iter_receipts",
    "second_opinion_invoke",
    "second_opinion_oracle",
    "verifier_discrimination",
    "codex_ledger",
    "second_brain",
    "intent",
    "intent_cli",
    "intent_migrate",
    "refdocs_index",
)
REMOVED_MAKE_OPTIONS = (
    "--add",
    "--remove",
    "--promote",
    "--add-domain",
    "--audit",
    "--ref-folders",
    "--sibling-repos",
    "--second-brain-vault-path",
    "--second-brain-project-id",
    "--second-opinion-models",
    "--autonomy-persistent",
)
REMOVED_SUBCOMMANDS = ("health", "security-scan", "configure-second-brain", "autopilot")


def _run(*argv: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", *argv],
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


@pytest.mark.parametrize("module", REMOVED_MODULES)
def test_a_removed_module_is_gone(tmp_path: Path, module: str) -> None:
    assert importlib.util.find_spec(f"harness_maker.{module}") is None
    assert _run("harness_maker.hm", module, "--help", cwd=tmp_path).returncode != 0


@pytest.mark.parametrize("option", REMOVED_MAKE_OPTIONS)
def test_a_removed_make_option_is_rejected(tmp_path: Path, option: str) -> None:
    proc = _run("harness_maker.cli", "make", str(tmp_path), "--autoloop", option, "x", cwd=tmp_path)
    assert proc.returncode == 2, proc.stderr[-500:]
    assert not (tmp_path / ".claude").exists()


def test_autonomy_level_stays_a_make_option(tmp_path: Path) -> None:
    """auto_full is how unattended runs (the bench) pass an unstamped SPEC, so it stays live."""
    argv = ("harness_maker.cli", "make", str(tmp_path), "--autoloop", "--preset", "Side")
    proc = _run(*argv, "--targets", "claude-code", "--autonomy-level", "auto_full", cwd=tmp_path)
    assert proc.returncode == 0, proc.stderr[-1000:]
    assert 'level: "auto_full"' in (tmp_path / ".claude" / "harness.yaml").read_text()


@pytest.mark.parametrize("sub", REMOVED_SUBCOMMANDS)
def test_a_removed_subcommand_is_rejected(tmp_path: Path, sub: str) -> None:
    assert _run("harness_maker.cli", sub, "--help", cwd=tmp_path).returncode == 2


def test_check_has_no_mutation_option(tmp_path: Path) -> None:
    proc = _run(
        "harness_maker.check", "--slug", "x", "--root", str(tmp_path), "--mutation", cwd=tmp_path
    )
    assert proc.returncode == 2


def test_default_written_diet_skills_do_not_warn_but_a_0_64_name_still_does() -> None:
    """A 0.67 default install listed the hm-diet skills itself; warning on every `make` about
    a value the user never chose (and cannot clear by re-rendering) is noise (review P2)."""
    from harness_maker.inert_keys import inert_key_warnings

    defaults = ["agent-quality-rubric", "ai-readiness-rubric", "context-linter", "intent-layer"]
    assert inert_key_warnings({"skills": {"enabled": defaults}}) == []
    warned = inert_key_warnings({"skills": {"enabled": [*defaults, "conditional-router"]}})
    assert len(warned) == 1
    assert "conditional-router" in warned[0]
    assert "intent-layer" not in warned[0]
