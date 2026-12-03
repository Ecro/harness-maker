"""Repo-wide test fixtures — the session-env pin, owned in ONE place.

`tests/unit/conftest.py` has pinned `CLAUDECODE` / `CLAUDE_ENV_FILE` / `HM_SESSION_ID`
since the 2026-06-21 fix for `[fail:design] runtime-env-gate-dead-on-arrival`. Every other
test directory inherited nothing, so `tests/integration/test_fresh_install_readiness.py`
read the developer's live Claude session and failed (Side 53 < 66, Production 46 < 72) when
run from inside one — while passing under `env -u CLAUDECODE`. A release procedure that
tells the operator to run a suite locally cannot have a suite whose colour depends on which
shell they used.

Lifting the pin here rather than copying it into four more conftests: unlike the
install-ref pin next door (four deliberate copies, because a shared helper's import is
rootdir-sensitive and a silently-unloaded pin is the failure IT prevents), this one needs
no import — pytest applies the rootdir conftest to every directory beneath it, and its
absence is loud rather than silent (`tests/integration/test_env_isolation.py` runs an inner
pytest with all three variables set and asserts the inner run is green).

Opt-out: mark a test `@pytest.mark.live_env` when it must observe the real environment.
Declaring the escape hatch here, once, is deliberate — an autouse fixture cannot be
overridden by a sibling fixture without one, so leaving it undefined means the first test
that needs the live env improvises a `setenv`-after-autouse that works only because of
fixture ordering nothing pins, and every later test copies that.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

_SESSION_ENV_KEYS = ("CLAUDECODE", "CLAUDE_ENV_FILE", "HM_SESSION_ID")

#: CI splits the suite into parallel jobs by setting this to `i/n` (SPEC-ci-shard-serial-nightly).
#: Unset everywhere else, so `hm check` and a bare `uv run pytest` run every test.
_SHARD_ENV = "HM_TEST_SHARD"


def parse_shard(spec: str) -> tuple[int, int]:
    """`"2/3"` → `(2, 3)`; anything else is an error, never a silent full or empty run."""
    parts = spec.split("/")
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        index, total = int(parts[0]), int(parts[1])
        if 1 <= index <= total:
            return index, total
    raise ValueError(f"{_SHARD_ENV} must be 'i/n' with 1 <= i <= n, got {spec!r}")


def shard_of(relpath: str, total: int) -> int:
    """By file, so `--dist loadfile`'s within-file ordering survives the split."""
    # sha256, not hash(): xdist workers recollect in their own processes, and str hashing is
    # salted per process, so the workers would disagree with the controller.
    digest = hashlib.sha256(relpath.replace(os.sep, "/").encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % total


def _shard_from_env() -> tuple[int, int] | None:
    spec = os.environ.get(_SHARD_ENV)
    if not spec:
        return None
    try:
        return parse_shard(spec)
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from None


def pytest_configure(config: pytest.Config) -> None:
    """Fail before xdist starts workers, where the error turns into opaque INTERNALERRORs."""
    _shard_from_env()


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    shard = _shard_from_env()
    if shard is None:
        return
    index, total = shard
    if total == 1:
        return
    root = config.rootpath
    keep: list[pytest.Item] = []
    drop: list[pytest.Item] = []
    for item in items:
        rel = os.path.relpath(item.path, root)
        (keep if shard_of(rel, total) == index - 1 else drop).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep


@pytest.fixture(autouse=True)
def _scrub_shard_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """A test that runs an inner pytest must not inherit the outer run's shard."""
    monkeypatch.delenv(_SHARD_ENV, raising=False)


#: The tests tree. `_redirect_ledger_writes` redirects a ledger append only when its target
#: would CONTAIN this directory — i.e. only when it resolved to this checkout, which is the
#: leak, and never when a test built its own repository under tmp_path.
_TESTS_ROOT = Path(__file__).resolve().parent


@pytest.fixture(autouse=True)
def _isolate_session_env(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove the Claude-session variables unless the test asks for them.

    `CLAUDECODE` is the one that bites: `readiness._dim_guardrails` treats it as "we are
    inside a Claude Code session" and then emits a hard-gating signal, so an unpinned run
    under Claude Code floors the `guardrails` dimension to 0 and drags every composite
    assertion down with it.
    """
    if request.node.get_closest_marker("live_env") is not None:
        return
    for key in _SESSION_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
