"""The retired /hm:loop Stop gate, kept as an exit-0 stub (SPEC-hm-diet).

Why it stays: a `settings.json` or `.codex/hooks.json` that was never re-rendered still runs
this module, and a missing module would print an error on every call. Why it does nothing:
/hm:loop and autopilot were retired in 0.64.0 and their code was removed.
"""

from __future__ import annotations

import contextlib
import sys


def main(argv: list[str] | None = None) -> int:  # noqa: ARG001 — old callers pass flags
    """Drain the hook payload so the host never sees a broken pipe, then succeed."""
    with contextlib.suppress(Exception):  # closed stdin is `None`; a hook must never fail here
        sys.stdin.read()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
