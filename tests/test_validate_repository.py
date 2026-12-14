from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import validate_repository


def test_validate_file_rejects_duplicate_yaml_keys(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    config = Path("config.yaml")
    (tmp_path / config).write_text("name: one\nname: two\n", encoding="utf-8")

    with pytest.raises(ValueError, match="duplicate YAML key"):
        validate_repository.validate_file(config)


def test_authored_file_filters_exclude_generated_and_third_party() -> None:
    paths = [
        Path("src/module.py"),
        Path("data/domain_research/generated.md"),
        Path("data/written_curriculums/generated.md"),
        Path("examples/vfe/node_modules/package/README.md"),
        Path("uv.lock"),
    ]

    assert validate_repository.authored_text_files(paths) == [Path("src/module.py")]


def test_validate_authored_terms_flags_policy_violations(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    source = Path("src/example.py")
    (tmp_path / "src").mkdir()
    provider_line = "# " + "simulated" + " API test"
    stale_path_line = "# use " + "Languages" + "/old"
    (tmp_path / source).write_text(
        f"real line\n{provider_line}\n{stale_path_line}\n",
        encoding="utf-8",
    )

    failures = validate_repository.validate_authored_terms(source)

    assert any("prohibited authored terminology" in failure for failure in failures)
    expected_stale_message = "stale " + "Languages" + "/ path"
    assert any(expected_stale_message in failure for failure in failures)


def test_validate_authored_terms_allows_protocol_wording(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    source = Path("src/client.py")
    (tmp_path / "src").mkdir()
    (tmp_path / source).write_text("OpenAI-compatible protocol\n", encoding="utf-8")

    assert validate_repository.validate_authored_terms(source) == []


def test_validate_markdown_links_detects_broken_and_escaping_links(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "page.md").write_text(
        "[ok](target.md)\n[missing](missing.md)\n[escape](../outside.md)\n",
        encoding="utf-8",
    )
    (docs / "target.md").write_text("ok\n", encoding="utf-8")

    failures = validate_repository.validate_markdown_links(Path("docs/page.md"))

    assert any("broken local link: missing.md" in failure for failure in failures)
    assert any("broken local link: ../outside.md" in failure for failure in failures)


def test_tracked_config_files_include_untracked_candidates() -> None:
    paths = [Path("pyproject.toml"), Path("README.md"), Path("data.json")]

    assert validate_repository.tracked_config_files(paths) == [
        Path("data.json"),
        Path("pyproject.toml"),
    ]


def test_documentation_index_requires_every_authored_page(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "documentation-index.md").write_text(
        "[index](documentation-index.md)\n[page](./page.md#section)\n"
        "`README.md`\n`other/README.md`\n",
        encoding="utf-8",
    )
    paths = [
        Path("docs/documentation-index.md"),
        Path("docs/page.md"),
        Path("docs/README.md"),
        Path("docs/other/README.md"),
        Path("docs/_generated/report.md"),
        Path("README.md"),
        Path("docs/config.json"),
    ]

    assert validate_repository.validate_documentation_index(paths) == []
    paths.append(Path("docs/other/new.md"))
    assert validate_repository.validate_documentation_index(paths) == [
        "docs/documentation-index.md: missing documentation page: other/new.md"
    ]


def test_compiled_examples_must_embed_the_locked_lucide_version(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    monkeypatch.setattr(
        validate_repository, "EXAMPLE_BUILDS", {"examples/efe": "efe-compiled.html"}
    )
    example = tmp_path / "examples" / "efe"
    example.mkdir(parents=True)
    (example / "package-lock.json").write_text(
        json.dumps({"packages": {"node_modules/lucide-react": {"version": "1.84.0"}}}),
        encoding="utf-8",
    )
    (example / "efe-compiled.html").write_text(
        "/* @license lucide-react v0.294.0 - ISC */\n", encoding="utf-8"
    )

    assert validate_repository.validate_compiled_examples() == [
        "examples/efe/efe-compiled.html: embeds lucide-react 0.294.0; "
        "examples/efe/package-lock.json pins 1.84.0"
    ]


def test_main_rejects_an_unindexed_documentation_page(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    docs = tmp_path / "docs"
    docs.mkdir()
    index = Path("docs/documentation-index.md")
    page = Path("docs/new.md")
    (tmp_path / index).write_text("[index](documentation-index.md)\n", encoding="utf-8")
    (tmp_path / page).write_text("# New page\n", encoding="utf-8")
    monkeypatch.setattr(validate_repository, "tracked_files", lambda: [index, page])

    assert validate_repository.main() == 1
    assert "missing documentation page: new.md" in capsys.readouterr().err


def test_capture_examples_reject_a_nested_canvas(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(validate_repository, "ROOT", tmp_path)
    monkeypatch.setattr(validate_repository, "EXAMPLE_BUILDS", {"example": "index.html"})
    example = tmp_path / "example"
    example.mkdir()
    (example / "index.html").write_text("/* @license lucide-react v1.0.0 */", encoding="utf-8")
    packages = {
        "node_modules/lucide-react": {"version": "1.0.0"},
        "node_modules/canvas": {"version": "3.2.3"},
        "node_modules/gifencoder": {"version": "2.0.1"},
        "node_modules/gifencoder/node_modules/canvas": {"version": "2.11.2"},
    }
    lock = example / "package-lock.json"
    lock.write_text(json.dumps({"packages": packages}), encoding="utf-8")
    assert validate_repository.validate_compiled_examples() == [
        "example/package-lock.json: capture needs exactly one top-level Canvas installation"
    ]
    del packages["node_modules/gifencoder/node_modules/canvas"]
    lock.write_text(json.dumps({"packages": packages}), encoding="utf-8")
    assert validate_repository.validate_compiled_examples() == []
