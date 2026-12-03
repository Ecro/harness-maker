"""SPEC-hm-overhaul-p1 AC-008: no hook command a 0.62 render shipped errors after the upgrade.

The corpus is every command in `.claude/settings.json`, `.codex/hooks.json` and
`.cursor/hooks.json` of db19f023 renders. Each one runs through `/bin/sh` as the host would,
with its `uv run --with <ref>` pointed at HEAD (and, for the reference exit, at db19f023), on
every payload kind with and without live loop and autopilot markers.
"""

from __future__ import annotations

import itertools
import json
import re
import shutil
import stat
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pytest

from harness_maker.loop_marker import format_marker_content
from tests._overhaul_p1_ref import REPO_ROOT, clean_env, init_project, ref_root, run_make

_WORKERS = 8
_WITH_RE = re.compile(r"--with\s+(?:\"[^\"]*\"|'[^']*'|\S+)")
_HOOK_FILES = (".claude/settings.json", ".codex/hooks.json", ".cursor/hooks.json")
_SESSION = "s-ac008"

_SHIM = """#!{python}
import os, sys
args = sys.argv[1:]
if not args or args[0] != "run":
    sys.exit("uv shim: unsupported call " + repr(args))
args, ref = args[1:], None
while args and args[0].startswith("--"):
    if args[0] == "--with":
        ref, args = args[1], args[2:]
    else:
        args = args[1:]
if ref is None or not args or args[0] != "python":
    sys.exit("uv shim: unsupported call " + repr(sys.argv))
env = dict(os.environ, PYTHONPATH=os.path.join(ref, "src"))
os.execve({python!r}, [{python!r}, *args[1:]], env)
"""


@dataclass(frozen=True)
class _Hook:
    file: str
    event: str
    matcher: str
    command: str


def _strip_frontmatter(text: str) -> str:
    return text.split("---", 2)[2] if text.startswith("---") else text


def _hooks_of(project: Path) -> list[_Hook]:
    out: list[_Hook] = []
    for rel in _HOOK_FILES:
        path = project / rel
        if not path.is_file():
            continue
        data = json.loads(_strip_frontmatter(path.read_text(encoding="utf-8")))
        for event, entries in data.get("hooks", {}).items():
            for entry in entries:
                matcher = str(entry.get("matcher") or "")
                commands = (
                    [entry["command"]]
                    if "command" in entry
                    else [h["command"] for h in entry.get("hooks", [])]
                )
                out.extend(_Hook(rel, event, matcher, c) for c in commands)
    return out


def _tool(matcher: str) -> tuple[str, dict[str, object]]:
    if "apply_patch" in matcher and "Write" not in matcher:
        patch = "*** Begin Patch\n*** Add File: src/app.py\n+x = 1\n*** End Patch\n"
        return "apply_patch", {"command": patch, "input": patch}
    if "Write" in matcher or "Edit" in matcher:
        return "Write", {"file_path": "src/app.py", "content": "x = 1\n"}
    return "Bash", {"command": "ls -la"}


def _payloads(hook: _Hook, project: Path, trigger: str = "auto") -> dict[str, str]:
    tool_name, tool_input = _tool(hook.matcher)
    if "file_path" in tool_input:
        tool_input = {**tool_input, "file_path": str(project / "src" / "app.py")}
    event = hook.event[0].upper() + hook.event[1:]
    camel = hook.event[0].lower() + hook.event[1:]
    common: dict[str, object] = {"tool_name": tool_name, "tool_input": tool_input}
    if event == "PostToolUse":
        common["tool_response"] = {"stdout": "", "success": True}
    if event == "PreCompact":
        common["trigger"] = trigger
    if event == "SessionStart":
        common["source"] = "startup"
    if event == "Stop":
        common["stop_hook_active"] = False
    claude = {
        "session_id": _SESSION,
        "transcript_path": str(project / "transcript.jsonl"),
        "cwd": str(project),
        "hook_event_name": event,
        **common,
    }
    codex = {"session_id": _SESSION, "turn_id": "t1", "cwd": str(project), "hook_event_name": event}
    cursor = {
        "cursor_version": "2.6.0",
        "conversation_id": "c1",
        "generation_id": "g1",
        "hook_event_name": camel,
        "workspace_roots": [str(project)],
        "status": "completed",
        **common,
    }
    return {
        "empty": "",
        "garbage": "{not json",
        "claude": json.dumps(claude),
        "codex": json.dumps({**codex, **common}),
        "cursor": json.dumps(cursor),
    }


def _arm_markers(project: Path) -> None:
    worktree = project / ".worktrees" / "execute-ac008"
    worktree.mkdir(parents=True, exist_ok=True)
    (project / ".claude" / ".hm-loop-active").write_text(
        format_marker_content(_SESSION, [worktree]), encoding="utf-8"
    )
    # A leftover 0.67 autopilot marker (SPEC-hm-diet retired the writer; the file can remain).
    (project / ".claude" / f".hm-autopilot-{_SESSION}").write_text(
        json.dumps({"level": "auto_safe", "pipeline": ["spec", "execute"]}), encoding="utf-8"
    )


def _run(
    command: str, root: Path, project: Path, home: Path, payload: str, kind: str
) -> tuple[int, str]:
    pointed = _WITH_RE.sub(lambda _: f'--with "{root}"', command, count=1)
    extra = {"PATH": f"{home / '.local' / 'bin'}:{clean_env(home=home, src=root)['PATH']}"}
    if kind == "cursor":
        extra["CURSOR_PROJECT_DIR"] = str(project)
    elif kind != "codex":
        extra["CLAUDE_PROJECT_DIR"] = str(project)
        extra["CLAUDE_ENV_FILE"] = str(project / ".claude-env")
    env = clean_env(home=home, src=root / "src", **extra)
    env.pop("PYTHONPATH")
    try:
        r = subprocess.run(
            ["/bin/sh", "-c", pointed],
            input=payload,
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return -9, "timeout"
    return r.returncode, r.stderr


@pytest.fixture(scope="module")
def corpus(
    tmp_path_factory: pytest.TempPathFactory,
) -> tuple[Path, dict[tuple[str, str, str, str], tuple[_Hook, Path]]]:
    """Every distinct (event, matcher, command, file) of the db19f023 renders, with its tree.

    The file and matcher are part of the key: the same spec_gate command ships on Claude's
    `Write|Edit|MultiEdit` and on Codex's `apply_patch`, and each needs its own payload.
    """
    base = tmp_path_factory.mktemp("ac008")
    ref = ref_root(base)
    cells = list(itertools.product(("Side", "Production"), ("block", "warn"), (True, False)))

    def render(cell: tuple[str, str, bool]) -> Path:
        preset, strictness, worktree = cell
        project = init_project(base / f"render-{preset}-{strictness}-{worktree}")
        r = run_make(
            project,
            [
                "--autoloop",
                "--preset",
                preset,
                "--strictness",
                strictness,
                "--targets",
                "claude-code,cursor,codex",
                "--worktree" if worktree else "--no-worktree",
            ],
            src=ref / "src",
            home=base / "render-home",
        )
        assert r.returncode == 0, r.stderr[-2000:]
        return project

    with ThreadPoolExecutor(_WORKERS) as pool:
        projects = list(pool.map(render, cells))
    found: dict[tuple[str, str, str, str], tuple[_Hook, Path]] = {}
    for project in projects:
        for hook in _hooks_of(project):
            command = _WITH_RE.sub("--with <REF>", hook.command)
            key = (hook.event.lower(), hook.matcher, command, hook.file)
            found.setdefault(key, (hook, project))
    return ref, found


def _copy(project: Path, dest: Path, *, markers: bool) -> Path:
    shutil.copytree(project, dest, ignore=shutil.ignore_patterns(".backup-*"), symlinks=True)
    if markers:
        _arm_markers(dest)
    return dest


def _shim_home(home: Path) -> Path:
    bin_dir = home / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    shim = bin_dir / "uv"
    shim.write_text(_SHIM.format(python=sys.executable), encoding="utf-8")
    shim.chmod(shim.stat().st_mode | stat.S_IEXEC)
    return home


_MODULE_RE = re.compile(r"python -m ([\w.]+)")
#: Every module a 0.62 hook ran. The floor keeps a corpus regression (a hook file that stopped
#: parsing, a dedupe key that collapsed two files) from passing on fewer cells.
_MODULE_FLOOR = frozenset(
    {
        "harness_maker.telemetry",
        "harness_maker.worktree",
        "harness_maker.hooks.loop_gate",
        "harness_maker.hooks.autopilot_autoarm",
        "harness_maker.hooks.flush_session",
        "harness_maker.hooks.post_write_reminder",
        "harness_maker.hooks.sessionid_envfile",
        "harness_maker.gates.permission_gate",
        "harness_maker.gates.worktree_gate",
        "harness_maker.gates.spec_gate",
    }
)


def _module(hook: _Hook) -> str:
    match = _MODULE_RE.search(hook.command)
    assert match, hook.command
    return match.group(1)


def _verdict(
    hook: _Hook,
    project: Path,
    kind: str,
    markers: bool,
    trigger: str,
    *,
    head: Path,
    ref: Path,
    home: Path,
    scratch: Path,
) -> str | None:
    """None when the cell holds AC-008; otherwise the line that says why it does not."""
    tag = f"{scratch.name}-{kind}-{markers}-{trigger}"
    head_p = _copy(project, scratch / f"head-{tag}", markers=markers)
    ref_p = _copy(project, scratch / f"ref-{tag}", markers=markers)
    head_payload = _payloads(hook, head_p, trigger)[kind]
    ref_payload = _payloads(hook, ref_p, trigger)[kind]
    head_exit, head_err = _run(hook.command, head, head_p, home, head_payload, kind)
    ref_exit, _ = _run(hook.command, ref, ref_p, home, ref_payload, kind)
    ok = head_exit == 0 or (head_exit == 2 and ref_exit == 2)
    if ok and "Traceback" not in head_err:
        return None
    return (
        f"{hook.file} {hook.event} [{hook.matcher}] {_module(hook)} "
        f"[{kind}, markers={markers}, trigger={trigger}]: HEAD exit {head_exit}, "
        f"db19f023 exit {ref_exit}: {head_err.strip()[-300:]}"
    )


def _triggers(hook: _Hook) -> tuple[str, ...]:
    return ("auto", "manual") if hook.event.lower() == "precompact" else ("auto",)


def test_ac008_every_shipped_hook_command_is_safe(
    tmp_path: Path, corpus: tuple[Path, dict[tuple[str, str, str, str], tuple[_Hook, Path]]]
) -> None:
    ref, hooks = corpus
    files = {h.file for h, _ in hooks.values()}
    assert files == set(_HOOK_FILES), f"corpus misses a hook file: {sorted(files)}"
    modules = {_module(h) for h, _ in hooks.values()}
    assert modules >= _MODULE_FLOOR, f"corpus lost modules: {sorted(_MODULE_FLOOR - modules)}"
    assert any(
        h.file == ".codex/hooks.json" and "apply_patch" in h.matcher for h, _ in hooks.values()
    ), "the Codex apply_patch entries were folded into another file's"
    home = _shim_home(tmp_path / "home")
    jobs = [
        (i, hook, project, kind, markers, trigger)
        for i, (hook, project) in enumerate(hooks.values())
        for markers in (False, True)
        for trigger in _triggers(hook)
        for kind in _payloads(hook, project)
    ]
    assert any(t == "manual" for *_, t in jobs), "no PreCompact manual cell"

    def cell(job: tuple[int, _Hook, Path, str, bool, str]) -> str | None:
        i, hook, project, kind, markers, trigger = job
        scratch = tmp_path / f"c{i}"
        scratch.mkdir(exist_ok=True)
        return _verdict(
            hook,
            project,
            kind,
            markers,
            trigger,
            head=REPO_ROOT,
            ref=ref,
            home=home,
            scratch=scratch,
        )

    with ThreadPoolExecutor(_WORKERS) as pool:
        failures = [f for f in pool.map(cell, jobs) if f]
    assert not failures, f"{len(failures)}/{len(jobs)} cells violate AC-008:\n" + "\n".join(
        failures[:30]
    )


def test_ac008_a_hook_that_raises_is_reported(
    tmp_path: Path, corpus: tuple[Path, dict[tuple[str, str, str, str], tuple[_Hook, Path]]]
) -> None:
    """Negative control: the same verdict must fail a cell whose module raises."""
    _ref, hooks = corpus
    stub = tmp_path / "stub"
    (stub / "src").mkdir(parents=True)
    (stub / "src" / "ac008_stub_raises.py").write_text(
        'raise RuntimeError("ac008 negative control")\n', encoding="utf-8"
    )
    real, project = next(iter(hooks.values()))
    hook = _Hook(
        real.file, real.event, real.matcher, f'uv run --with "{stub}" python -m ac008_stub_raises'
    )
    home = _shim_home(tmp_path / "home")
    scratch = tmp_path / "neg"
    scratch.mkdir()
    verdict = _verdict(
        hook, project, "claude", False, "auto", head=stub, ref=stub, home=home, scratch=scratch
    )
    assert verdict is not None
    assert "ac008 negative control" in verdict
