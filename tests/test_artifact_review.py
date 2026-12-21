"""The publication review reads artifacts and cannot authorize curation."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.audit_artifacts import audit_artifacts
from scripts.curate_artifacts import apply_curation, plan_curation
from scripts.validate_outputs import validate_outputs


def _fixture(root: Path) -> dict[str, bytes]:
    inputs = {
        "data/domain_research/warning.md": b"# Study\n\nSee https://example.org/reference",
        "data/visualizations/a.csv": b"item\n1\n",
        "data/visualizations/b.csv": b"item\n1\n",
        "data/visualizations/other.csv": b"item\n2\n",
        "data/visualizations/broken.json": b"{}",
        "data/visualizations/marker.json": b'{"metadata":{"provider":"fixture"}}',
        "data/visualizations/tagged.json": (
            b'{"metadata":{"provider":"fixture","evidence_status":"synthetic"}}'
        ),
        "data/entity_research/no-validator.json": b'{"test":1}',
    }
    for relative, data in inputs.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return inputs


def test_validation_report_is_not_a_keep_list(tmp_path: Path) -> None:
    _fixture(tmp_path)
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps(audit_artifacts(tmp_path)))
    review = tmp_path / "review.json"
    review.write_text(json.dumps(validate_outputs(tmp_path, publication=True)))
    with pytest.raises(ValueError, match="keep"):
        plan_curation(audit, review)


def test_supported_keep_lists_are_still_explicit(tmp_path: Path) -> None:
    entries = sorted(_fixture(tmp_path))
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps(audit_artifacts(tmp_path)))
    review = tmp_path / "review.json"
    for body in [entries, {"keep": entries}, {"retained": entries}]:
        review.write_text(json.dumps(body))
        assert plan_curation(audit, review)["candidate_count"] == 0
    for body in ["{}", '{"keep":[],"retained":[]}', '{"keep":["a"],"keep":[]}']:
        review.write_text(body)
        with pytest.raises(ValueError, match="keep"):
            plan_curation(audit, review)


@pytest.mark.parametrize(
    "failure,remove",
    [
        ("changed", False),
        ("changed", True),
        ("missing", False),
        ("archive_collision", False),
        ("retained", True),
    ],
)
def test_curation_checks_retained_files_and_candidates_before_mutating(tmp_path, failure, remove):
    root = tmp_path / "project"
    entries = sorted(_fixture(root))
    audit = root / "audit.json"
    audit.write_text(json.dumps(audit_artifacts(root)))
    review = tmp_path / "keep.json"
    review.write_text(json.dumps([entries[-1]]))
    plan = plan_curation(audit, review)
    archive = tmp_path / "archive"
    last = entries[-2]
    if failure == "archive_collision":
        (archive / last).parent.mkdir(parents=True)
        (archive / last).write_bytes(b"existing archive")
    elif failure == "missing":
        (root / last).unlink()
    elif failure == "retained":
        (root / entries[-1]).write_bytes(b"revised since review")
    else:
        (root / last).write_bytes(b"revised since review")

    def snapshot():
        return {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    before = snapshot()
    with pytest.raises((FileNotFoundError, FileExistsError, ValueError)):
        apply_curation(plan, archive_dir=None if remove else archive, remove=remove)
    assert snapshot() == before


def test_curation_rechecks_the_review_and_preserves_the_selected_copy(tmp_path):
    root = tmp_path / "project"
    entries = _fixture(root)
    audit = root / "audit.json"
    audit.write_text(json.dumps(audit_artifacts(root)))
    review = tmp_path / "keep.json"
    first, second = ("data/visualizations/a.csv", "data/visualizations/b.csv")
    review.write_text(json.dumps([first]))
    plan = plan_curation(audit, review, only_duplicates=True)
    assert plan["retained_hashes"] == {first: hashlib.sha256(entries[first]).hexdigest()}
    review.write_text(json.dumps([second]))
    with pytest.raises(ValueError, match="no longer matches"):
        apply_curation(plan, archive_dir=None, remove=True)
    assert all((root / name).read_bytes() == data for name, data in entries.items())

    updated = plan_curation(audit, review, only_duplicates=True)
    assert apply_curation(updated, archive_dir=None, remove=True) == [first]
    assert not (root / first).exists()
    assert all(
        (root / name).read_bytes() == data for name, data in entries.items() if name != first
    )


@pytest.mark.parametrize("problem", ["errors", "duplicate", "incomplete"])
def test_inconsistent_audit_cannot_produce_a_plan(tmp_path: Path, problem):
    _fixture(tmp_path)
    report = audit_artifacts(tmp_path)
    if problem == "errors":
        report["errors"].append("incomplete scan")
    elif problem == "duplicate":
        report["files"].append(report["files"][0])
    else:
        del report["files"][0]["sha256"]
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps(report))
    review = tmp_path / "keep.json"
    review.write_text("[]")
    with pytest.raises(ValueError, match="audit manifest"):
        plan_curation(audit, review)


def test_review_preserves_overlaps_and_all_bytes(tmp_path: Path, capsys) -> None:
    from scripts.review_artifacts import main, review_artifacts

    inputs = _fixture(tmp_path)
    args = ["--root", str(tmp_path), "--json"]
    assert main(args) == 0
    output = capsys.readouterr().out
    assert main(args) == 0 and capsys.readouterr().out == output
    report = json.loads(output)
    assert report == review_artifacts(tmp_path)
    assert not {"files", "keep", "retained", "candidates"} & report.keys()
    rows = {Path(r["path"]).name: r for r in report["artifacts"]}
    assert len(rows) == report["summary"]["total"] == len(inputs)
    assert rows["no-validator.json"]["publication"] == "unassessed"
    assert rows["marker.json"]["has_provenance"] is True
    assert rows["marker.json"]["publication"] == "invalid"
    assert rows["broken.json"]["has_provenance"] is False
    assert rows["broken.json"]["errors"] and rows["broken.json"]["warnings"]
    assert rows["a.csv"]["duplicate_group"] == rows["b.csv"]["duplicate_group"]
    assert rows["a.csv"]["duplicate_group"] == rows["a.csv"]["sha256"]
    assert rows["other.csv"]["duplicate_group"] is None
    assert report["summary"]["by_review"] == {
        "invalid": 2,
        "unassessed": 1,
        "warning": 1,
        "duplicate": 2,
        "missing_provenance": 1,
        "other": 1,
    }
    for row in rows.values():
        assert hashlib.sha256(inputs[row["path"]]).hexdigest() == row["sha256"]
    assert str(tmp_path) not in output
    assert inputs == {
        p.relative_to(tmp_path).as_posix(): p.read_bytes()
        for p in tmp_path.rglob("*")
        if p.is_file()
    }
    audit = tmp_path / "audit.json"
    audit.write_text(json.dumps(audit_artifacts(tmp_path)))
    review = tmp_path / "review.json"
    review.write_text(output)
    with pytest.raises(ValueError, match="keep"):
        plan_curation(audit, review)
    with pytest.raises(ValueError, match="files"):
        plan_curation(review, audit)


def test_empty_or_unsafe_roots_never_produce_a_report(tmp_path: Path, capsys) -> None:
    from scripts.review_artifacts import main

    args = ["--root", str(tmp_path), "--json"]
    assert main(args) != 0
    assert not capsys.readouterr().out
    _fixture(tmp_path)
    alias = tmp_path / "data" / "visualizations" / "link.csv"
    alias.symlink_to("a.csv")
    assert main(args) != 0
    result = capsys.readouterr()
    assert not result.out and "symlink" in result.err


def test_disagreeing_inventories_fail_without_silently_dropping_rows(tmp_path: Path) -> None:
    from scripts.review_artifacts import combine_reports

    _fixture(tmp_path)
    first = audit_artifacts(tmp_path)
    validation = validate_outputs(tmp_path, publication=True)
    with pytest.raises(ValueError):
        combine_reports(first, validate_outputs(tmp_path))
    duplicate = [*validation["files"], validation["files"][0]]
    with pytest.raises(ValueError):
        combine_reports(first, {**validation, "files": duplicate})
    with pytest.raises(ValueError):
        combine_reports(first, {**validation, "files": validation["files"][:-1]})
    (tmp_path / "data" / "visualizations" / "new.csv").write_text("id\n")
    with pytest.raises(ValueError):
        combine_reports(first, validate_outputs(tmp_path, publication=True))


def test_rejects_a_changed_source_during_real_validation(tmp_path: Path, monkeypatch) -> None:
    from scripts import review_artifacts as reviewer

    _fixture(tmp_path)
    source = tmp_path / "data" / "visualizations" / "a.csv"

    def edit_after_read(root, *, publication):
        findings = validate_outputs(root, publication=publication)
        source.write_bytes(b"item\n3\n")
        return findings

    monkeypatch.setattr(reviewer, "validate_outputs", edit_after_read)
    with pytest.raises(ValueError, match="changed"):
        reviewer.review_artifacts(tmp_path)


@pytest.mark.parametrize("content", ["[]", '{"artifacts":null}', '{"inputs":0}'])
def test_corrupt_visualization_manifest_stops_review(tmp_path: Path, capsys, content) -> None:
    from scripts.review_artifacts import main

    _fixture(tmp_path)
    manifest = tmp_path / "data" / "visualizations" / "visualization_manifest.json"
    manifest.write_text(content)
    assert main(["--root", str(tmp_path), "--json"]) == 1
    result = capsys.readouterr()
    assert not result.out and "manifest" in result.err
    assert any(
        row["path"].endswith("visualization_manifest.json") and not row["valid"]
        for row in validate_outputs(tmp_path, publication=True)["files"]
    )


def test_non_object_research_is_an_invalid_row(tmp_path: Path) -> None:
    from scripts.review_artifacts import review_artifacts

    _fixture(tmp_path)
    invalid = tmp_path / "data" / "domain_research" / "untyped.json"
    invalid.write_text("[]")
    report = review_artifacts(tmp_path)
    row = next(row for row in report["artifacts"] if row["path"].endswith("untyped.json"))
    assert row["publication"] == "invalid"


@pytest.mark.parametrize("filename", ["languages.yaml", "languages.md"])
def test_requested_checkout_supplies_translation_config(tmp_path: Path, monkeypatch, filename):
    from scripts.review_artifacts import review_artifacts

    monkeypatch.setenv("START_REPO_ROOT", str(tmp_path / "unrelated"))
    config = tmp_path / "data" / "config" / filename
    config.parent.mkdir(parents=True)
    source = tmp_path / "data" / "written_curriculums" / "lesson" / "complete_curriculum_1.md"
    source.parent.mkdir(parents=True)
    source.write_text("Source text.")
    doc = tmp_path / "data" / "translated_curriculums" / "reader" / "lesson_curriculum_1.md"
    doc.parent.mkdir(parents=True)
    doc.write_text("---\nlanguage: Spanish\nscript: Latin\nevidence_status: test\n---\nTexto.\n")
    for mapping in ("Latin", "Arabic"):
        yaml = f"target_languages: [Spanish]\nscript_mappings:\n  Spanish: {mapping}\n"
        config.write_text(yaml if filename.endswith("yaml") else f"---\n{yaml}---\n")
        review = review_artifacts(tmp_path)
        row = next(r for r in review["artifacts"] if r["path"].endswith(doc.name))
        notices = row["warnings"]
        assert any("expected Arabic script" in msg for msg in row["errors"]) == (
            mapping == "Arabic"
        )
        assert any("configured mapping" in msg for msg in notices) == (mapping != "Latin")
        assert (
            review["configuration"][f"data/config/{filename}"]
            == hashlib.sha256(config.read_bytes()).hexdigest()
        )


def test_review_refuses_symlinked_configuration(tmp_path: Path) -> None:
    from scripts.review_artifacts import review_artifacts

    _fixture(tmp_path)
    directory = tmp_path / "data" / "config"
    directory.mkdir()
    (directory / "languages.yaml").symlink_to(tmp_path / "absent")
    with pytest.raises(ValueError, match="symlink language"):
        review_artifacts(tmp_path)
