"""Tests for the path utilities module."""

from __future__ import annotations

import pytest

from src.common.paths import (
    data_audience_research_dir,
    data_domain_research_dir,
    data_root,
    data_translated_curriculums_dir,
    data_visualizations_dir,
    data_written_curriculums_dir,
    ensure_dir,
    find_repo_root,
    repo_root,
)


def test_find_repo_root_from_file():
    """Test finding repo root from current file location."""
    root = find_repo_root(__file__)
    assert root.exists()
    assert root.is_dir()
    # Should find either .git or README.md in the root
    assert (root / ".git").exists() or (root / "README.md").exists()


@pytest.mark.parametrize("metadata", ["[project]\nname='another-project'", "[invalid", ""])
def test_discovery_stops_at_unrelated_workspace(monkeypatch, tmp_path, metadata):
    monkeypatch.delenv("START_REPO_ROOT", raising=False)
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text("[project]\nname='start'", encoding="utf-8")
    nested = tmp_path / "unrelated"
    (nested / "src").mkdir(parents=True)
    (nested / "pyproject.toml").write_text(metadata, encoding="utf-8")
    with pytest.raises(RuntimeError, match="Unable to locate"):
        find_repo_root(nested / "src" / "module.py")


def test_find_repo_root_from_none():
    """Test finding repo root with None parameter (uses __file__)."""
    root = find_repo_root(None)
    assert root.exists()
    assert root.is_dir()


def test_repo_root():
    """Test getting the repository root."""
    root = repo_root()
    assert root.exists()
    assert root.is_dir()
    # Should be the same as find_repo_root
    assert root == find_repo_root()


def test_canonical_paths_are_used():
    """The canonical project layout is rooted under data/."""
    assert data_root() == repo_root() / "data"


def test_data_layout_is_canonical():
    assert data_domain_research_dir().parent == data_root()


def test_ensure_dir_new(tmp_path):
    """Test creating a new directory."""
    new_dir = tmp_path / "new_directory"
    assert not new_dir.exists()

    result = ensure_dir(new_dir)

    assert result.exists()
    assert result.is_dir()
    assert result.resolve() == new_dir.resolve()


def test_ensure_dir_existing(tmp_path):
    """Test ensuring an existing directory."""
    existing_dir = tmp_path / "existing"
    existing_dir.mkdir()

    result = ensure_dir(existing_dir)

    assert result.exists()
    assert result.is_dir()
    assert result.resolve() == existing_dir.resolve()


def test_ensure_dir_nested(tmp_path):
    """Test creating nested directories."""
    nested_dir = tmp_path / "level1" / "level2" / "level3"
    assert not nested_dir.exists()

    result = ensure_dir(nested_dir)

    assert result.exists()
    assert result.is_dir()
    assert result.resolve() == nested_dir.resolve()


def test_data_root():
    """Test getting data root path."""
    data = data_root()
    # Should be repo_root / "data"
    expected = repo_root() / "data"
    assert data == expected


def test_data_directories_structure():
    """Test that all data directory functions return correct paths."""
    root = data_root()

    # Test each data directory
    assert data_written_curriculums_dir() == root / "written_curriculums"
    assert data_translated_curriculums_dir() == root / "translated_curriculums"
    assert data_visualizations_dir() == root / "visualizations"
    assert data_audience_research_dir() == root / "audience_research"
    assert data_domain_research_dir() == root / "domain_research"


def test_path_relationships():
    """Test that paths have correct parent-child relationships."""
    root = repo_root()

    assert data_root().parent == root
