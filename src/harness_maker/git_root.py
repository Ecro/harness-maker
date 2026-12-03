"""Find a repository's main checkout from anywhere inside it (shared by several CLIs)."""

from __future__ import annotations

import subprocess
from pathlib import Path


def git_stdout(args: list[str], cwd: Path) -> str | None:
    """Return git's stdout, or None for any failure — including a missing binary.

    Callers use it on never-block paths, so a missing or broken `git` must not raise.
    """
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def _is_linked_worktree(cwd: Path) -> bool:
    """`--git-dir` and `--git-common-dir` differ only in a linked worktree (observed 2026-07-25).

    In a base checkout both are `.git`, and under `git init --separate-git-dir` both point at the
    external dir, so equality is exactly "this is the main worktree".
    """
    gd = git_stdout(["rev-parse", "--git-dir"], cwd)
    common = git_stdout(["rev-parse", "--git-common-dir"], cwd)
    if gd is None or common is None:
        return False
    return (cwd / gd.strip()).resolve() != (cwd / common.strip()).resolve()


def resolve_base_root(cwd: Path) -> Path:
    """The main worktree's root, from anywhere inside (or outside) the repo.

    `--show-toplevel` is the answer everywhere EXCEPT a linked worktree, where it returns the
    worktree itself; there, `git worktree list --porcelain`'s first entry is the main worktree.
    Under `git init --separate-git-dir` that first entry is the external git dir, not a checkout,
    so the candidate is confirmed to be a checkout before it is trusted.
    """
    cwd = cwd.resolve()
    if _is_linked_worktree(cwd):
        out = git_stdout(["worktree", "list", "--porcelain"], cwd)
        if out:
            for line in out.splitlines():
                if not line.startswith("worktree "):
                    continue
                candidate = Path(line[len("worktree ") :].strip()).resolve()
                if git_stdout(["rev-parse", "--show-toplevel"], candidate):
                    return candidate
                break
    top = git_stdout(["rev-parse", "--show-toplevel"], cwd)
    if top and top.strip():
        return Path(top.strip()).resolve()
    return cwd
