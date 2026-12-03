"""Reasoning-chain authority parity (PLAN-second-opinion-acceptance-gate ADR-008).

The interesting part is the direction. An earlier draft of this work treated the
`consensus-arbiter`'s 4-step chain as the divergence and planned to delete TRACE from it,
locking that in with a `no TRACE` grep. That was backwards: `_partials/reasoning.md.j2`
mandates four steps, `_partials/finding_schema.md.j2` specifies the emitted `reasoning`
field as the 4-step chain, and the arbiter says explicitly that it matches the partial. The
outliers were the CONSUMERS that compared three — review's Step 4b and `code-verifier`'s
own DROP rubric. Those consumers and the arbiter are gone (SPEC-hm-diet), so what is left is
the authority check and the three-step scope fence.

Two sites remain 3-step and are deliberately out of scope: `spec-validator_body.md.j2` and
`test-reviewer_body.md.j2`. Neither is on the `/hm:review` acceptance path this work owns,
and editing the spec-validator's prose mid-task would have changed the artifact that was
validating the plan. They are named here so the next reader does not re-derive the
"single outlier" premise this test exists to correct.
"""

from __future__ import annotations

from pathlib import Path

_TEMPLATES = Path(__file__).parents[2] / "src" / "harness_maker" / "templates"

_FOUR_STEP_SOURCE = _TEMPLATES / "agents" / "_partials" / "reasoning.md.j2"
# SPEC-hm-diet retired the consensus-arbiter and code-verifier agents with the second opinion;
# review.md.j2 had already gone in 0.64.0. Their checks left with them.


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_authority_really_mandates_four_steps() -> None:
    """Discrimination guard. Every assertion below is premised on the shared partial being
    the 4-step authority; if that premise ever flips, the rest of this module is wrong and
    should fail loudly rather than keep enforcing a stale direction."""
    body = _text(_FOUR_STEP_SOURCE).lower()
    for step in ("observe", "trace", "infer", "conclude"):
        assert step in body, f"the shared reasoning partial no longer names {step!r}"


def test_the_two_deferred_three_step_sites_are_still_the_only_ones() -> None:
    """Scope fence. If a THIRD 3-step site appears, the follow-up note in ADR-008 is no
    longer accurate and this test should force it to be revisited."""
    agents = (_TEMPLATES / "agents").glob("*_body.md.j2")
    three_step = sorted(p.name for p in agents if "OBSERVE → INFER → CONCLUDE" in _text(p))
    assert three_step == ["spec-validator_body.md.j2", "test-reviewer_body.md.j2"], (
        f"unexpected 3-step site set: {three_step}"
    )
