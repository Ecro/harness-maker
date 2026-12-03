"""Phase 0 — command-surface registry SSOT + misroute guard.

PLAN-command-surface-registry ADR-002/004: one source of truth for the
`python -m harness_maker[.<module>]` surface, powering the runtime did-you-mean
guard (B) and the CI parse tests (C).
"""

from __future__ import annotations

from harness_maker import command_registry as cr


def test_registry_nonempty_and_unique_verb_owner() -> None:
    assert cr.MODULES
    assert cr.resolve_owners("digest") == frozenset({"world_model"})


def test_known_verb_collisions_are_multi_owner() -> None:
    # validator C3: one verb, several modules.
    assert cr.resolve_owners("report") == frozenset({"economics", "review_effect"})
    assert cr.resolve_owners("list") == frozenset({"test_runners", "proposals"})


def test_worktree_is_manual_dispatch_and_guarded() -> None:
    assert cr.MODULES["worktree"].shape == "manual-dispatch"
    assert cr.MODULES["worktree"].guarded is True


def test_flagonly_module_empty_subcommands_and_unguarded() -> None:
    assert cr.MODULES["telemetry"].subcommands == frozenset()
    assert cr.MODULES["telemetry"].guarded is False


def test_typer_host_has_subcommands_but_guard_exempt() -> None:
    assert "make" in cr.MODULES["cli"].subcommands
    assert cr.MODULES["cli"].guarded is False
    assert "make" in cr.TYPER_ALIASES


def test_guard_redirects_cross_module(capsys) -> None:  # type: ignore[no-untyped-def]
    rc = cr.misroute_guard("memory_md", ["digest", "--root", "."])
    assert rc == 2
    err = capsys.readouterr().err
    assert "python -m harness_maker.world_model digest --root ." in err
    assert "invalid choice" not in err


def test_guard_lists_all_owners_on_collision(capsys) -> None:  # type: ignore[no-untyped-def]
    rc = cr.misroute_guard("spec_machine", ["report"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "python -m harness_maker.economics report" in err
    assert "python -m harness_maker.review_effect report" in err


def test_guard_passes_valid_subcommand() -> None:
    assert cr.misroute_guard("world_model", ["digest", "--root", "."]) is None


def test_guard_ignores_flag_first_and_empty() -> None:
    assert cr.misroute_guard("world_model", ["--help"]) is None
    assert cr.misroute_guard("world_model", []) is None


def test_guard_noop_for_unguarded_modules() -> None:
    assert cr.misroute_guard("telemetry", ["anything"]) is None
    assert cr.misroute_guard("cli", ["bogus"]) is None
    assert cr.misroute_guard("nonexistent_module", ["x"]) is None


def test_guard_fails_open_on_registry_unknown_token() -> None:
    # A token owned by NO module returns None (fail-open) — the guard must never
    # false-redirect a valid subcommand this registry happens to under-list.
    assert cr.misroute_guard("worktree", ["totally-unknown-verb"]) is None


def test_guard_or_none_resolves_and_matches_misroute_guard(capsys) -> None:  # type: ignore[no-untyped-def]
    assert cr.guard_or_none("world_model", ["consolidate"]) == 2
    _ = capsys.readouterr()
    assert cr.guard_or_none("world_model", ["digest"]) is None
