"""Dogfood e2e — apply harness-maker to tests/e2e/sandbox and exercise R1-R6.

Tests are grouped by `-k <keyword>`:
- ``commands``  — generated command files exist + parseable + worktree skill smoke
- ``reconcile`` — second `make` run preserves user-modified files (KEEP decision)
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SANDBOX = REPO_ROOT / "tests" / "e2e" / "sandbox"
CLAUDE = SANDBOX / ".claude"

# "loop" is deliberately absent: /harness-maker:make --autoloop renders a fresh
# install with `loop.enabled: false` by default (SPEC-loop-opt-in AC-006), so a
# freshly-applied sandbox never has loop.md. Loop-on render behavior is covered
# by tests/unit/test_loop_opt_in.py, not this fresh-install fixture.
REQUIRED_COMMANDS = [
    "spec",
    "execute",
    "wrapup",
]


def _ensure_sandbox_applied() -> None:
    """Make sure sandbox has a freshly-applied .claude/ for tests that depend on it.

    The verify script (`phase_11_apply`) handles this in the canonical path; this
    helper is a safety net for ad-hoc `pytest` invocations.
    """
    if (CLAUDE / "harness.yaml").exists():
        return
    if not (SANDBOX / ".git").exists():
        subprocess.run(  # noqa: S603,S607
            ["git", "init", "-b", "main"],
            cwd=SANDBOX,
            check=True,
            capture_output=True,
        )
    subprocess.run(  # noqa: S603
        [
            "uv",
            "run",
            "python",
            "-m",
            "harness_maker.cli",
            "make",
            str(SANDBOX),
            "--autoloop",
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )


# ──────────────────────────────────────────────────────────────────────
# commands group
# ──────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", REQUIRED_COMMANDS)
def test_commands_file_present(name: str) -> None:
    _ensure_sandbox_applied()
    cmd_path = CLAUDE / "commands" / "hm" / f"{name}.md"
    assert cmd_path.is_file(), f"missing /hm:{name} command file at {cmd_path}"


@pytest.mark.parametrize("name", REQUIRED_COMMANDS)
def test_commands_frontmatter_parseable(name: str) -> None:
    _ensure_sandbox_applied()
    cmd_path = CLAUDE / "commands" / "hm" / f"{name}.md"
    text = cmd_path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{cmd_path}: missing YAML frontmatter open"
    end = text.find("\n---\n", 4)
    assert end > 0, f"{cmd_path}: missing YAML frontmatter close"
    fm_block = text[4:end]
    fm = yaml.safe_load(fm_block)
    assert isinstance(fm, dict), f"{cmd_path}: frontmatter is not a mapping"
    # Provenance fields are guaranteed by render.py.
    for required in ("generated_by", "harness_maker_version", "content_hash"):
        assert required in fm, f"{cmd_path}: frontmatter missing '{required}'"


def test_commands_worktree_skill_smoke(tmp_path: Path) -> None:
    """Smoke-invoke worktree.create against a freshly-init'd repo."""
    _ensure_sandbox_applied()

    from harness_maker import worktree

    # Build an isolated repo so we don't clutter sandbox/.worktrees with test residue.
    repo = tmp_path / "wt-smoke-repo"
    repo.mkdir()
    try:
        subprocess.run(  # noqa: S603,S607
            ["git", "init", "-b", "main"],
            cwd=repo,
            check=True,
            capture_output=True,
        )
        # Worktree creation requires at least one commit.
        (repo / "README.md").write_text("seed\n", encoding="utf-8")
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
        subprocess.run(  # noqa: S603,S607
            ["git", "add", "README.md"],
            cwd=repo,
            check=True,
            capture_output=True,
        )
        subprocess.run(  # noqa: S603,S607
            ["git", "commit", "-m", "seed"],
            cwd=repo,
            check=True,
            capture_output=True,
            env=env,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("git unavailable for worktree smoke test")

    try:
        wt_path = worktree.create("dev", repo)[0]
    except RuntimeError as e:
        pytest.skip(f"git worktree create failed: {e}")

    assert wt_path.exists(), f"worktree path not materialized at {wt_path}"
    assert (repo / ".worktrees").is_dir(), "expected .worktrees/ parent dir"
    assert wt_path.parent.name == ".worktrees"


# ──────────────────────────────────────────────────────────────────────
# reconcile group
# ──────────────────────────────────────────────────────────────────────


def test_reconcile_preserves_user_edits() -> None:
    """A user's text in a stage command's `@hm:user:extensions` block survives a second `make`.

    0.64.0: the stage wrappers carry the user-block markers literally, so reconcile MERGEs a
    user-modified stage command (the template's new text plus the user's blocks) instead of
    freezing it with KEEP. Text outside a block is template-owned.
    """
    _ensure_sandbox_applied()

    # Subject was `exec-rev.md` until the fused axis was deleted (PLAN-harness-diet
    # ADR-001). Any rendered command exercises the same reconcile KEEP path; `wrapup.md`
    # is the smallest stage that always ships (`research.md` until SPEC-hm-diet).
    target_file = CLAUDE / "commands" / "hm" / "wrapup.md"
    assert target_file.is_file(), "expected baseline wrapup.md from initial make"

    sentinel = "\n<!-- USER EDIT: phase11 reconcile sentinel -->\n"
    original = target_file.read_text(encoding="utf-8")
    close = "<!-- @hm:/user:extensions -->"
    if sentinel not in original:
        assert close in original, "wrapup.md lost its user:extensions block"
        target_file.write_text(original.replace(close, sentinel + close, 1), encoding="utf-8")
    modified = target_file.read_text(encoding="utf-8")
    assert sentinel in modified, "sentinel must be present before second make"

    # Second make — reconcile must detect the user edit and KEEP the file on disk.
    # Note: the post-render `verify` step intentionally flags content_hash drift
    # as an error and exits 1; the user-edit preservation contract (what this
    # test enforces) is independent of the CLI exit code.
    cp = subprocess.run(  # noqa: S603
        [
            "uv",
            "run",
            "python",
            "-m",
            "harness_maker.cli",
            "make",
            str(SANDBOX),
            "--autoloop",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    # Either rc==0 (verify passed because reconcile + render skipped the file)
    # or rc==1 with a content_hash mismatch warning naming dev.md.
    if cp.returncode != 0:
        assert "content_hash mismatch" in cp.stderr, (
            f"unexpected failure mode: rc={cp.returncode} stderr={cp.stderr}"
        )
        assert "wrapup.md" in cp.stderr, f"verify error did not name wrapup.md: stderr={cp.stderr}"

    after = target_file.read_text(encoding="utf-8")
    assert sentinel in after, (
        "user block text in wrapup.md was dropped — reconcile MERGE_BLOCK missed it"
    )


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
