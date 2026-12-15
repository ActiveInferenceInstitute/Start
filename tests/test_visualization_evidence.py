"""A manifest may confer provenance only on the bytes it identifies."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.audit_artifacts import audit_artifacts
from scripts.review_artifacts import review_artifacts
from scripts.validate_outputs import validate_outputs
from src.pipeline import parse_visualization_response


def bundle(root: Path) -> tuple[Path, Path, Path]:
    source = root / "data/written_curriculums/reader/complete_curriculum_1.md"
    chart = root / "data/visualizations/metrics/counts.csv"
    manifest = chart.parents[1] / "visualization_manifest.json"
    source.parent.mkdir(parents=True)
    chart.parent.mkdir(parents=True)
    source.write_bytes(b"# Reader\n\nWords.\n")
    chart.write_bytes(b"count\n1\n")

    def record(path):
        return {
            "path": path.relative_to(path.parents[1]).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    payload = {
        "kind": "visualization_bundle",
        "schema_version": "1.0",
        # This is descriptive producer metadata. Resolve paths in the supplied checkout.
        "input_root": str(root / "nonexistent"),
        "inputs": [{**record(source), "item_id": "reader"}],
        "artifacts": [{**record(chart), "size_bytes": chart.stat().st_size, "kind": "csv"}],
    }
    manifest.write_text(json.dumps(payload))
    return source, chart, manifest


def assert_invalid(root, chart, manifest, reason):
    audit = audit_artifacts(root)
    assert chart.relative_to(root).as_posix() in audit["unprovenanced"]
    assert any(reason in error for error in audit["errors"])
    report = validate_outputs(root, publication=True)
    row = next(r for r in report["files"] if r["path"].endswith(manifest.name))
    assert not row["valid"] and any(reason in error for error in row["errors"])
    with pytest.raises(ValueError, match="Inventory failed"):
        review_artifacts(root)


@pytest.mark.parametrize("changed", ["source", "chart"])
def test_stale_bytes_revoke_bundle_evidence(tmp_path, changed):
    source, chart, manifest = bundle(tmp_path)
    assert not audit_artifacts(tmp_path)["errors"]
    before = review_artifacts(tmp_path)
    row = next(r for r in before["artifacts"] if r["path"].endswith(chart.name))
    assert row["has_provenance"] and row["publication"] == "valid"
    (source if changed == "source" else chart).write_bytes(b"count\n2\n")
    assert_invalid(tmp_path, chart, manifest, "hash mismatch")


@pytest.mark.parametrize("group", ["inputs", "artifacts"])
@pytest.mark.parametrize("fault", ["empty", "duplicate", "missing", "alias", "symlink", "record"])
def test_reject_incomplete_or_ambiguous_manifest(tmp_path, group, fault):
    source, chart, manifest = bundle(tmp_path)
    path = source if group == "inputs" else chart
    data = json.loads(manifest.read_text())
    rows = data[group]
    if fault == "empty":
        rows.clear()
    elif fault == "duplicate":
        rows.append(rows[0])
    elif fault == "missing":
        rows[0]["path"] = "missing.txt"
    elif fault == "alias":
        rows[0]["path"] = "other/../" + rows[0]["path"]
    elif fault == "symlink":
        alias = path.with_suffix(".old")
        path.rename(alias)
        path.symlink_to(alias)
    else:
        rows[0] = None
    manifest.write_text(json.dumps(data))
    if fault == "symlink" and group == "artifacts":
        # Symlinks themselves never enter the inventory.
        assert any("symlink" in error for error in audit_artifacts(tmp_path)["errors"])
        report = validate_outputs(tmp_path, publication=True)
        assert not next(r for r in report["files"] if r["path"].endswith(manifest.name))["valid"]
    else:
        assert_invalid(tmp_path, chart, manifest, "manifest")


def test_stage_uses_explicit_input_root(tmp_path):
    source, chart, manifest = bundle(tmp_path)
    paths = [str(chart), str(manifest)]
    assert parse_visualization_response(paths, input_root=source.parents[1]).quality.valid
    source.write_bytes(b"changed")
    assert not parse_visualization_response(paths, input_root=source.parents[1]).quality.valid
    # Without a trusted input root the standalone parser validates only output bytes.
    assert parse_visualization_response(paths).quality.valid


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("schema_version", "wrong"),
        ("kind", "other"),
        ("size_bytes", True),
        ("size_bytes", 103),
        ("sha256", None),
        ("sha256", "abc"),
        ("path", ""),
        ("path", "./metrics/counts.csv"),
        ("path", "metrics\\counts.csv"),
        ("path", "metrics/\0counts.csv"),
    ],
)
def test_manifest_schema_and_declared_bytes(tmp_path, key, value):
    source, chart, manifest = bundle(tmp_path)
    data = json.loads(manifest.read_text())
    target = data if key in {"schema_version", "kind"} else data["artifacts"][0]
    target[key] = value
    manifest.write_text(json.dumps(data))
    assert_invalid(tmp_path, chart, manifest, "manifest")
    result = parse_visualization_response([str(manifest)], input_root=source.parents[1])
    assert not result.quality.valid


def test_linked_input_directory_and_manifest_are_rejected(tmp_path):
    source, chart, manifest = bundle(tmp_path)
    alias = source.parent.with_name("alias")
    alias.symlink_to(source.parent, target_is_directory=True)
    data = json.loads(manifest.read_text())
    data["inputs"][0]["path"] = f"alias/{source.name}"
    manifest.write_text(json.dumps(data))
    assert_invalid(tmp_path, chart, manifest, "symlink boundary")
    original = manifest.with_suffix(".old")
    manifest.rename(original)
    manifest.symlink_to(original)
    result = parse_visualization_response([str(manifest)])
    assert len(result.quality.errors) == 1
    assert "regular file" in result.quality.errors[0]
