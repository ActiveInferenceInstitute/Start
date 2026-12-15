"""Publication checks must reproduce the curriculum used at generation time."""

from pathlib import Path
from typing import Any

import pytest

from scripts.validate_outputs import validate_outputs
from src.perplexity.translation import save_translation
from src.pipeline.artifacts import sha256_text

FIRST = "# Prior\n\nInitial beliefs before observing the data."
SECOND = FIRST + "\n\n## Posterior\n\nUpdated beliefs after the data."
PARITY = "translated heading count differs from source"


def translation(root: Path, source: str, entity: str = "reader") -> Path:
    folder = root / "data/written_curriculums" / entity
    folder.mkdir(parents=True)
    for revision, text in enumerate((FIRST, SECOND)):
        (folder / f"complete_curriculum_{revision}.md").write_bytes(
            text.replace("\n", "\r\n").encode()
        )
    return save_translation(
        str(root / "data/translated_curriculums"),
        entity,
        "Spanish",
        "# Previa\n\nLas creencias iniciales antes de observar los datos.",
        metadata={"source_sha256": sha256_text(source), "evidence_status": "derived_translation"},
    )


def check(root: Path, publication: bool = False) -> dict[str, Any]:
    findings = validate_outputs(root, publication=publication)["files"]
    (row,) = (f for f in findings if f["path"].startswith("data/translated_curriculums/"))
    return row


@pytest.mark.parametrize("entity", ["reader", "New Readers", "reader_curriculum_group"])
@pytest.mark.parametrize("publication", [False, True])
def test_source_selected_by_recorded_text_hash(
    tmp_path: Path, entity: str, publication: bool
) -> None:
    translation(tmp_path, FIRST, entity)
    row = check(tmp_path, publication)
    assert row["metrics"]["translation_quality"]["source_heading_count"] == 1
    assert PARITY not in row["warnings"] + row["errors"]


def test_pinned_mismatch_stays_visible_when_newer_file_would_pass(tmp_path: Path) -> None:
    translation(tmp_path, SECOND)
    folder = tmp_path / "data/written_curriculums/reader"
    (folder / "complete_curriculum_9.md").write_text(FIRST, encoding="utf-8")
    assert PARITY in check(tmp_path)["warnings"]
    assert PARITY in check(tmp_path, True)["errors"]


@pytest.mark.parametrize(
    "replacement", ["", "bad", "0" * 64, "bad\nsource_sha256: " + sha256_text(FIRST)]
)
def test_invalid_or_unmatched_hash_cannot_fall_back(tmp_path: Path, replacement: str) -> None:
    path = translation(tmp_path, FIRST)
    path.write_text(path.read_text().replace(sha256_text(FIRST), replacement), encoding="utf-8")
    for publication in (True, False):
        row = check(tmp_path, publication)
        assert not row["valid"]
        assert any("source_sha256" in msg for msg in row["errors"])
        assert "translation_quality" not in row["metrics"]


def test_lesson_text_is_not_source_metadata(tmp_path: Path) -> None:
    path = translation(tmp_path, FIRST)
    field = f"source_sha256: {sha256_text(FIRST)}\n"
    path.write_text(path.read_text().replace(field, "") + "\n" + field, encoding="utf-8")
    assert PARITY in check(tmp_path)["warnings"]


@pytest.mark.parametrize("boundary", ["symlink", "parent", "other", "traversal", "unreadable"])
def test_source_must_belong_to_same_audience(tmp_path: Path, boundary: str) -> None:
    path = translation(tmp_path, FIRST)
    folder = tmp_path / "data/written_curriculums/reader"
    source = folder / "complete_curriculum_0.md"
    if boundary == "unreadable":
        source.write_bytes(b"\xff")
    elif boundary == "parent":
        folder.rename(tmp_path / "external")
        folder.symlink_to(tmp_path / "external", target_is_directory=True)
    elif boundary == "symlink":
        source.rename(tmp_path / "external.md")
        source.symlink_to(tmp_path / "external.md")
    else:
        other = folder.parent / "other"
        other.mkdir()
        source.rename(other / source.name)
        claimed = "other" if boundary == "other" else "../written_curriculums/other"
        text = path.read_text().replace("original_entity: reader", f"original_entity: {claimed}")
        path.write_text(text, encoding="utf-8")
    row = check(tmp_path)
    assert any("source_sha256" in msg for msg in row["errors"])
    assert "translation_quality" not in row["metrics"]


def test_source_header_needs_closing_delimiter(tmp_path: Path) -> None:
    path = translation(tmp_path, FIRST)
    path.write_text(path.read_text().replace("\n---\n", "\n"), encoding="utf-8")
    assert any("source_sha256" in msg for msg in check(tmp_path)["errors"])


def test_missing_source_directory_is_not_a_match(tmp_path: Path) -> None:
    translation(tmp_path, FIRST)
    (tmp_path / "data/written_curriculums").rename(tmp_path / "elsewhere")
    assert any("source_sha256" in msg for msg in check(tmp_path)["errors"])
