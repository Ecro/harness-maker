"""Phase 7 tests: Codex skills dual-render + 6 stage skills.

`plan` was removed by SPEC-plan-stage-absorption (IRR-001), taking `@hm-plan` with it.

RED before Phase 7:
- templates/codex/stage_skill.md.j2 does not exist
- _codex_stage_skills() returns [] (stub)
- _codex_target_files() lacks .agents/skills/ paths

GREEN after Phase 7:
- stage_skill.md.j2 renders valid SKILL.md frontmatter
- hm-spec skill description mentions "harness-maker spec stage"
- _codex_target_files() includes 9 existing + 7 stage + 1 loop = 19 skill paths

ADR-001 overrides ADR-008: stage skills now embed procedure bodies directly,
not via AGENTS.md reference. The AGENTS.md assertion has been removed.
"""

from __future__ import annotations

import pytest

from harness_maker.render import _make_env
from harness_maker.synthesize import (
    _ALL_SKILLS,
    _ATOMIC_STAGES,
    _codex_stage_skills,
    _codex_target_files,
)

_STAGES = _ATOMIC_STAGES  # ["research", "spec", "execute", "review", "wrapup", "verify"]


def _render_stage_skill(stage: str) -> str:
    """`config` is required, exactly as the real render supplies it.

    The wrapper includes `step_manifest.md.j2`, whose autopilot picker reads
    `config.autonomy.level`. That used to be reachable only behind an `is_codex is defined`
    guard, so a context without `config` happened to render — an accident of short-circuit
    order, not a supported call. The gate is deliberately NOT weakened to `config is defined`:
    under StrictUndefined a production path that forgot `config` should fail loudly, not drop
    the picker in silence.
    """
    from harness_maker.models import HarnessConfig

    env = _make_env()
    tpl = env.get_template("codex/stage_skill.md.j2")
    return tpl.render(
        stage=stage,
        config=HarnessConfig().model_dump(mode="json"),
        harness_maker_src_path="/fake/src/path",
    )


# ── stage_skill.md.j2 ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("stage", _STAGES)
def test_stage_skill_renders_non_empty(stage: str) -> None:
    """codex/stage_skill.md.j2 must render non-empty content for each stage."""
    rendered = _render_stage_skill(stage)
    assert rendered.strip(), f"Stage skill for {stage!r} rendered empty"


@pytest.mark.parametrize("stage", _STAGES)
def test_stage_skill_has_yaml_frontmatter(stage: str) -> None:
    """Stage skill SKILL.md must start with YAML frontmatter (---\\n)."""
    rendered = _render_stage_skill(stage)
    assert rendered.startswith("---\n"), f"Stage skill {stage!r} missing YAML frontmatter"


@pytest.mark.parametrize("stage", _STAGES)
def test_stage_skill_has_name_field(stage: str) -> None:
    """Stage skill frontmatter must contain name: hm-<stage>."""
    rendered = _render_stage_skill(stage)
    assert f"name: hm-{stage}" in rendered, (
        f"Stage skill {stage!r} missing 'name: hm-{stage}' in frontmatter"
    )


@pytest.mark.parametrize("stage", _STAGES)
def test_stage_skill_has_description_field(stage: str) -> None:
    """Stage skill frontmatter must contain a non-empty description."""
    rendered = _render_stage_skill(stage)
    assert "description:" in rendered, (
        f"Stage skill {stage!r} missing 'description:' in frontmatter"
    )


def test_stage_skill_spec_mentions_harness_maker() -> None:
    """hm-spec SKILL.md must mention 'harness-maker' in its description (was hm-research).

    ADR-001 overrides ADR-008: procedures are embedded in the skill body, not
    delegated via AGENTS.md. The AGENTS.md assertion is intentionally removed.
    """
    rendered = _render_stage_skill("spec")
    assert "harness-maker" in rendered.lower(), "hm-spec skill missing 'harness-maker' reference"
    assert "spec stage" in rendered.lower(), "hm-spec skill description must mention 'spec stage'"


# ── synthesize: _codex_stage_skills ───────────────────────────────────────────


def test_codex_stage_skills_returns_one_per_stage() -> None:
    """_codex_stage_skills() returns one entry per atomic stage (three since SPEC-hm-diet)."""
    specs = _codex_stage_skills()
    assert len(specs) == 3, f"Expected 3 stage skill specs, got {len(specs)}"


def test_codex_stage_skills_output_paths() -> None:
    """Each stage skill must have output path .agents/skills/hm-<stage>/SKILL.md."""
    specs = _codex_stage_skills()
    out_paths = {out for _, out, _ in specs}
    for stage in _STAGES:
        assert f".agents/skills/hm-{stage}/SKILL.md" in out_paths, (
            f"Missing stage skill output path for stage {stage!r}"
        )


# ── synthesize: _codex_target_files includes 9 + 7 + 1 + 1 = 18 skill paths ──


def test_codex_target_files_includes_existing_skills() -> None:
    """_codex_target_files() must include all 9 existing skills at .agents/skills/."""
    out_paths = {out for _, out, _ in _codex_target_files()}
    for skill in _ALL_SKILLS:
        assert f".agents/skills/{skill}/SKILL.md" in out_paths, (
            f"_codex_target_files missing existing skill {skill!r}"
        )


def test_codex_target_files_includes_stage_skills() -> None:
    """_codex_target_files() must include all 6 stage skills at .agents/skills/hm-<stage>/."""
    out_paths = {out for _, out, _ in _codex_target_files()}
    for stage in _STAGES:
        assert f".agents/skills/hm-{stage}/SKILL.md" in out_paths, (
            f"_codex_target_files missing stage skill hm-{stage!r}"
        )


def test_codex_target_files_total_skill_count() -> None:
    """_codex_target_files() emits 9 base + 7 stage + 1 loop + 1 loop-p5-batch + 1 help = 19.

    ADR-0007 (0.22.3) removed 2 skills (research-crawler + relevance-filter)
    when scrapping the external_risks layer; base count dropped 11 → 9.
    loop-p5-batch skill added (PLAN-latency-worktree-step-preview ADR-006);
    count 18 → 19.
    """
    out_paths = [
        out
        for _, out, _ in _codex_target_files()
        if out.startswith(".agents/skills/") and out.endswith("/SKILL.md")
    ]
    # Lazy-loaded reference files are dependencies, not additional skills.
    # 19 → 20 (2026-07-30, PLAN-second-opinion-acceptance-gate ADR-011): the
    # `second-opinion-gate` skill. This is the second of two enumeration constants the new
    # skill moved — `[fail:test] enumeration-tests-not-updated-with-new-rendered-artifact`
    # is exactly this family, so if a third one surfaces later, look for a count these two
    # greps missed rather than assuming the render is wrong.
    #
    # 20 → 21 (2026-08-01, PLAN-dep-map-alias-imports ADR-005): the
    # `targeted-test-selection` skill. Same two constants moved again
    # (`synthesize._ALL_SKILLS` and this one), plus `interview._ALL_SKILLS` /
    # `_SIDE_ENABLED_SKILLS` for the enabled lists.
    #
    # 21 → 22 (2026-09-16, SPEC-intent-world-model-objective-layer S13): the `intent-layer`
    # skill. Same constants again (`synthesize._ALL_SKILLS`, `interview._ALL_SKILLS`, the Side
    # enabled list, this count).
    #
    # 22 → 23 (2026-09-19, SPEC-mission-context-loop): the `project-knowledge` skill. Same
    # constants (`synthesize._ALL_SKILLS`, `interview._ALL_SKILLS`, the Side enabled list,
    # this count, `test_synthesize_codex`'s base).
    #
    # 22 → 23 (2026-10-02, SPEC-world-model-name): the `/<handle>` world-model router skill,
    # rendered at a user-named path from `skills/world-model/`; it is NOT in `_ALL_SKILLS`.
    #
    # 23 → 12 (0.64.0, SPEC-hm-overhaul-p1): hm-review and hm-verify retired with their
    # stages; security-scanner, verify-before-completion, targeted-test-selection,
    # conditional-router, autoloop-driver and refdocs-search retired; second-opinion-gate
    # renders only with `second_opinion.models` (off in this default config). 6 base + the
    # world-model router + 4 stage + help.
    #
    # 12 → 11 (SPEC-opus55-stale-cuts): worktree-isolator retired.
    #
    # 11 → 5 (SPEC-hm-diet): intent-layer and the three rubric skills, hm-research and hm-help
    # retired. project-knowledge + the world-model router + 3 stage skills.
    assert len(out_paths) == 5, f"Expected 5 skill paths, got {len(out_paths)}"
