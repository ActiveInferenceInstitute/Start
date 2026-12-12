from __future__ import annotations

import subprocess

import pytest

from src.repos.cloning import (
    RepoInfo,
    cleanup_failed_clones,
    clone_repository,
    get_cloned_repositories,
    get_repository_status,
    update_repository,
)


def _git(*args: str, cwd=None) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def _local_remote(tmp_path):
    bare = tmp_path / "remote.git"
    source = tmp_path / "source"
    # Name the bare repository's default branch explicitly: `git init`'s default
    # depends on the machine's git version and configuration (master on some
    # hosts, main on others), and a HEAD dangling at a branch that is never
    # pushed decides what a clone checks out.
    _git("init", "--bare", "-b", "main", str(bare))
    _git("init", "-b", "main", str(source))
    _git("config", "user.email", "tests@example.invalid", cwd=source)
    _git("config", "user.name", "START tests", cwd=source)
    (source / "README.md").write_text("initial", encoding="utf-8")
    _git("add", ".", cwd=source)
    _git("commit", "-m", "initial", cwd=source)
    _git("remote", "add", "origin", str(bare), cwd=source)
    _git("push", "-u", "origin", "main", cwd=source)
    return bare, source


def test_clone_and_status_use_real_git(tmp_path):
    bare, _ = _local_remote(tmp_path)
    destination = tmp_path / "clones" / "project"
    unsafe_default = clone_repository(RepoInfo("default", str(bare), shallow=False), destination)
    assert not unsafe_default.success
    assert "HTTPS repository sources" in (unsafe_default.error_message or "")
    result = clone_repository(
        RepoInfo("project", str(bare), shallow=False),
        destination,
        allow_unsafe_sources=True,
    )
    assert result.success
    assert (destination / ".git").exists()
    status = get_repository_status(destination)
    assert status["is_git_repo"] is True
    assert status["branch"] == "main"
    assert status["errors"] == []


def test_update_is_fast_forward_only(tmp_path):
    bare, source = _local_remote(tmp_path)
    destination = tmp_path / "clones" / "project"
    assert clone_repository(
        RepoInfo("project", str(bare), shallow=False),
        destination,
        allow_unsafe_sources=True,
    ).success
    (source / "README.md").write_text("updated", encoding="utf-8")
    _git("add", ".", cwd=source)
    _git("commit", "-m", "update", cwd=source)
    _git("push", cwd=source)
    success, message = update_repository(destination)
    assert success, message
    assert (destination / "README.md").read_text(encoding="utf-8") == "updated"


def test_clone_rejects_unsafe_names_and_destinations(tmp_path):
    unsafe = clone_repository(
        RepoInfo("../outside", "https://example.invalid/repo"), tmp_path / "x"
    )
    assert not unsafe.success
    assert "Unsafe repository name" in unsafe.error_message
    bare, _ = _local_remote(tmp_path)
    destination = tmp_path / "clones" / "project"
    destination.mkdir(parents=True)
    result = clone_repository(
        RepoInfo("project", str(bare), shallow=False),
        destination,
        force=False,
        base_dir=tmp_path / "other",
        allow_unsafe_sources=True,
    )
    assert not result.success
    assert "outside clone root" in result.error_message


def test_failed_clone_removes_new_partial_destination(tmp_path):
    destination = tmp_path / "clones" / "missing"
    result = clone_repository(
        RepoInfo("missing", str(tmp_path / "missing-remote.git"), shallow=False), destination
    )
    assert result.success is False
    assert not destination.exists()


def test_gnn_registration_carries_the_pinned_revision():
    """The GNN checklist pin is registration provenance, not a checkout check."""
    from src.repos.cloning import get_predefined_repositories

    registered = get_predefined_repositories()["gnn"]
    assert registered.revision == "574a43ed25670d52e1e6c0a8418ab25cb2f47041"
    assert registered.url.endswith("Generalized_Notation_Notation/")
    positional = RepoInfo("plain", "https://example.invalid/repo")
    assert positional.revision == ""


def test_cleanup_only_removes_incomplete_children(tmp_path):
    clones = tmp_path / "clones"
    clones.mkdir()
    (clones / "partial").mkdir()
    good = clones / "good"
    (good / ".git").mkdir(parents=True)
    assert cleanup_failed_clones(clones) == ["partial"]
    assert good.exists()


def test_cloned_repositories_are_sorted(tmp_path):
    clones = tmp_path / "clones"
    for name in ("zeta", "alpha"):
        (clones / name / ".git").mkdir(parents=True)
    assert [name for name, _ in get_cloned_repositories(clones)] == ["alpha", "zeta"]


def test_invalid_concurrency_is_rejected():
    from src.repos.cloning import clone_multiple_repositories

    with pytest.raises(ValueError, match="max_concurrent"):
        clone_multiple_repositories([], max_concurrent=0)


def test_update_and_status_refuse_unsafe_repo_config(tmp_path):
    """Post-clone git ops must refuse repos whose config enables hooks/filters."""
    bare, source = _local_remote(tmp_path)
    destination = tmp_path / "clones" / "project"
    assert clone_repository(
        RepoInfo("project", str(bare), shallow=False),
        destination,
        allow_unsafe_sources=True,
    ).success
    config_path = destination / ".git" / "config"
    config_path.write_text(
        (config_path.read_text(encoding="utf-8") + "\n[core]\n\thooksPath = /tmp/evil-hooks\n"),
        encoding="utf-8",
    )
    ok, message = update_repository(destination)
    assert not ok
    assert "refusing" in message.lower()
    status = get_repository_status(destination)
    assert status["errors"] and "refusing" in status["errors"][0].lower()


def test_public_companion_selection_preserves_existing_destinations(tmp_path):
    from src.repos.cloning import clone_all_repositories, get_predefined_repositories

    catalog = get_predefined_repositories()
    expected = {
        "rxinfer": ("ActiveInferenceImplementations", "main"),
        "activeinference": ("ActInf_RxInfer", "main"),
        "pymdp": ("pymdp", "master"),
    }
    for key, (project, branch) in expected.items():
        info = catalog[key]
        assert info.url == f"https://github.com/ActiveInferenceInstitute/{project}"
        assert info.branch == branch
        assert info.category == "active_inference"

    # Occupied destinations exercise the real batch selector without a network call.
    for name in catalog:
        (tmp_path / name).mkdir()
        (tmp_path / name / "notes").write_text(name, encoding="utf-8")
    for category in (None, "active_inference"):
        results = clone_all_repositories(base_dir=tmp_path, category=category)
        selected = {r.repo_name for r in results}
        assert selected == {
            key for key, info in catalog.items() if category is None or info.category == category
        }
        assert set(expected) <= selected
        for result in results:
            assert not result.success
            assert "already exists" in (result.error_message or "")
            notes = tmp_path / result.repo_name / "notes"
            assert notes.read_text(encoding="utf-8") == result.repo_name
