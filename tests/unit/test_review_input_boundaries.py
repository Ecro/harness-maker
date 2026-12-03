"""The three out-of-diff P1s from review round 1, plus the injection they share a shape with.

All four are the same mistake in four places: a value that arrives from OUTSIDE the harness —
a diff line, a filename in that diff, a slug the user typed — is used to build a command, a
path, or a ref, without anything in between. None of them needed a clever fix; each needed
the boundary to exist at all.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from harness_maker import freeze

# ── freeze: a slug becomes both a ref and a filesystem path ──────────────────


@pytest.mark.parametrize(
    "slug",
    ["../escape", "a/b", "", "-rf", "x\ny", "..", "with space"],
)
def test_a_traversing_slug_is_refused_by_every_freeze_entry_point(slug: str) -> None:
    """All three, because they fail differently and only one is obvious.

    git rejects `..` in a refname by itself, so the ref builders look safe in isolation —
    but `review_base_stamp` is a plain filesystem join and would write outside the harness
    directory. A leading `-` is the third shape: it turns the ref into an option for the git
    plumbing command that receives it.
    """
    with pytest.raises(ValueError, match="slug must match"):
        freeze.review_base_ref(slug)
    with pytest.raises(ValueError, match="slug must match"):
        freeze.freeze_ref(slug, "confirm-1")
    with pytest.raises(ValueError, match="slug must match"):
        freeze.review_base_stamp(Path("/tmp"), slug)


def test_an_ordinary_slug_still_resolves(tmp_path: Path) -> None:
    """Non-vacuity: the guard must not reject the slugs this repo actually uses."""
    assert freeze.review_base_ref("review-loop-empirics").endswith("review-loop-empirics-base")
    stamp = freeze.review_base_stamp(tmp_path, "review-loop-empirics")
    assert stamp.is_relative_to(tmp_path)


def test_the_freeze_cli_diagnoses_a_bad_slug_instead_of_raising(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Every caller is a rendered step that reads this command's stdout as JSON."""
    assert freeze.main(["read-base", "--slug", "../x"]) == 2
    assert "slug must match" in capsys.readouterr().err
