"""Building the distribution and qualifying a publication are independent operations."""

import json
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

from scripts import audit_artifacts, validate_outputs


def test_source_build_excludes_generated_outputs_and_preserves_tools(
    tmp_path: Path, project_root: Path, python_environment
):
    # The locked editable install has already cached the build backend.
    # Building the wheel from the sdist exercises uv's archive name policy.
    subprocess.run(
        ["uv", "build", "--offline", "--out-dir", str(tmp_path)],
        cwd=project_root,
        env=python_environment,
        check=True,
        timeout=120,
    )
    (sdist,) = tmp_path.glob("*.tar.gz")
    (wheel,) = tmp_path.glob("*.whl")
    excluded = (*audit_artifacts.DEFAULT_ROOTS, "data/artifact-manifests")
    with tarfile.open(sdist) as archive:
        sources = {PurePosixPath(p).relative_to(sdist.name[:-7]) for p in archive.getnames()}
    assert PurePosixPath("data/config/languages.yaml") in sources
    assert PurePosixPath("data/prompts/translation.md") in sources
    with zipfile.ZipFile(wheel) as archive:
        installed = {PurePosixPath(p) for p in archive.namelist()}
        for name in ("src/pipeline/provenance.py", "scripts/validate_outputs.py"):
            assert PurePosixPath(name) in sources & installed
            assert archive.read(name) == (project_root / name).read_bytes()
    assert not [p for p in sources | installed if any(p.is_relative_to(root) for root in excluded)]


def test_empty_directory_cannot_pass_the_release_checks(tmp_path: Path, capsys):
    root = ["--root", str(tmp_path)]
    for command, strict in (
        (audit_artifacts.main, "--fail-on-unprovenanced"),
        (validate_outputs.main, "--publication"),
    ):
        assert command([*root, "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["summary"]["file_count"] == 0
        assert command([*root, "--json", "--check", strict]) == 1
        output = capsys.readouterr()
        assert json.loads(output.out)["summary"]["file_count"] == 0
        assert "No" in output.err and "--root" in output.err

    output = tmp_path / "data/domain_research/fixture.md"
    output.parent.mkdir(parents=True)
    output.write_text(
        "---\nprovider: local\nevidence_status: offline_fixture\n---\n\n"
        "# Fixture\n\nExample citation https://example.org/reference\n"
    )
    assert audit_artifacts.main([*root, "--check", "--fail-on-unprovenanced"]) == 0
    assert validate_outputs.main([*root, "--check", "--publication"]) == 0
