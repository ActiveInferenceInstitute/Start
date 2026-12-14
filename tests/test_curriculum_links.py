"""Protect curriculum readers without editing dated provider responses."""

from pathlib import Path

import pytest

from scripts.validate_repository import authored_text_files, validate_markdown_links
from src.perplexity.curriculum import save_complete_curriculum, save_section


@pytest.mark.parametrize(
    "body",
    [
        "[course](https.//example.org/course)",
        "[reference][c]\n\n[c]: HTTP.//example.org/archive",
        "| Demo |\n| --- |\n| [software](https.//example.org/pkg) |",
    ],
)
def test_bad_destinations_leave_no_partial_output(tmp_path: Path, body: str) -> None:
    with pytest.raises(ValueError, match="malformed HTTP"):
        save_section(str(tmp_path), "Reader", "Course", body)
    with pytest.raises(ValueError, match="malformed HTTP"):
        save_complete_curriculum(
            str(tmp_path),
            "Reader",
            {"First": "[good](https://example.org)", "Second": body},
            save_intermediate_results=True,
        )
    assert not list(tmp_path.iterdir())


def test_examples_are_not_active_links(tmp_path: Path) -> None:
    body = (
        "[current](https://example.org) [local](../notes.md) [anchor](#notes)\n"
        "`[literal](https.//example.org)`\n"
        "```md\n[fenced](https.//example.org)\n```"
    )
    paper = save_complete_curriculum(str(tmp_path), "Reader", {"First": body})
    assert body in paper.read_text(encoding="utf-8")


def test_current_reader_guides_are_checked_apart_from_dated_outputs() -> None:
    location = Path("data/written_curriculums")
    guides = [location / "README.md", location / "Coffee Roasting/README.md"]
    historical = location / "Coffee Roasting/complete_curriculum_20250903_173710.md"
    assert authored_text_files([historical, *guides]) == sorted(guides)
    for guide in guides:
        assert not validate_markdown_links(guide)
    for guide in [guides[1], Path("docs/architecture/data_outputs.md")]:
        text = guide.read_text(encoding="utf-8")
        assert "](https://www.tnu.ethz.ch/en/teaching/cpcourse)" in text
        assert "](https://github.com/infer-actively/pymdp)" in text


def test_assembled_document_resolves_cross_section_references(tmp_path: Path) -> None:
    sections = {"Lesson": "See [tool][pkg].", "Resources": "[pkg]: https.//example.org/p"}
    with pytest.raises(ValueError, match="malformed HTTP"):
        save_complete_curriculum(str(tmp_path), "Reader", sections)
    assert not list(tmp_path.iterdir())
