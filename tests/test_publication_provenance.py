"""Generated Markdown keeps the evidence of the request that produced it."""

import hashlib
import json
from pathlib import Path

import pytest
import yaml
from fixtures import LocalCompletionServer

from scripts.audit_artifacts import audit_artifacts
from scripts.review_artifacts import review_artifacts
from src.perplexity.curriculum import process_research_file, save_complete_curriculum
from src.perplexity.domain import analyze_domain
from src.perplexity.entity import research_target_audience
from src.perplexity.translation import process_translations_detailed
from src.pipeline.stages import process_research_directory_detailed


def _header(path: Path) -> dict:
    opening, header, _body = path.read_text(encoding="utf-8").split("---\n", 2)
    assert not opening
    return yaml.safe_load(header)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _inputs(root: Path) -> tuple[Path, Path]:
    research = root / "inputs" / "reader_research_1.md"
    research.parent.mkdir()
    research.write_text("## Prior\n" + "belief " * 40 + "\n## Update\n" + "evidence " * 40)
    foundation = root / "Synthetic_FEP-ActInf.md"
    foundation.write_bytes(b"Course reference\r\n")
    return research, foundation


@pytest.mark.parametrize("synthetic", [True, False])
def test_domain_markdown_carries_both_request_digests_and_models(tmp_path: Path, synthetic):
    domain = tmp_path / "water.md"
    domain.write_text("Water management")
    _, foundation = _inputs(tmp_path)
    if not synthetic:
        foundation = foundation.rename(tmp_path / "reference.md")
    responses = iter(["Analysis with a citation [1].", "", "Curriculum based on [1]."])
    with LocalCompletionServer(lambda _body: next(responses)) as server, server.client() as client:
        result = analyze_domain(
            client,
            str(domain),
            str(foundation),
            str(tmp_path / "data/domain_research"),
            model="first",
            fallback_models=("second",),
            max_retries=1,
        )

    review = review_artifacts(tmp_path)
    assert review["summary"]["without_provenance"] == 0
    assert review["summary"]["by_review"] == {"other": 2}
    data, markdown = map(Path, result.output_paths)
    record = json.loads(data.read_bytes())["metadata"]
    header = _header(markdown)
    assert header["evidence_status"] == ("synthetic_foundation" if synthetic else "source_material")
    assert header["provider"] == record["provider"] == "perplexity"
    assert header["model"] == record["model"] == "first"
    assert header["model_curriculum"] == record["model_curriculum"] == "second"
    assert header["prompt_sha256"] == record["prompt_sha256"]
    assert header["prompt_sha256_curriculum"] == record["prompt_sha256_curriculum"]
    assert header["domain_sha256"] == _digest(domain)
    assert header["fep_actinf_sha256"] == _digest(foundation)
    assert str(tmp_path) not in markdown.read_text()
    assert record["markdown_sha256"] == {markdown.name: _digest(markdown)}
    markdown.write_text(markdown.read_text() + "Later edit.")
    assert review_artifacts(tmp_path)["summary"]["by_review"]["invalid"] == 1


def test_intermediate_sections_use_their_own_generation_records(tmp_path: Path):
    research, foundation = _inputs(tmp_path)
    out = tmp_path / "data/written_curriculums"
    responses = iter(["Prior " * 110, "", "Posterior " * 110])
    with LocalCompletionServer(lambda _body: next(responses)) as server, server.client() as client:
        path = process_research_file(
            client,
            str(research),
            str(foundation),
            str(out),
            model="first",
            fallback_models=("second",),
            max_retries=1,
            save_intermediate_results=True,
        )
    assert path is not None
    report = review_artifacts(tmp_path)
    assert report["summary"]["by_review"] == {"other": 4}
    data = json.loads(path.with_suffix(".json").read_bytes())
    records = {r["section_name"]: r for r in data["metadata"]["generations"]}
    assert set(records) == {"Prior", "Update"}
    assert data["metadata"]["model"] == "first, second"
    for name, model in (("Prior", "first"), ("Update", "second")):
        (section,) = path.parent.glob(f"section_{name.lower()}_*.md")
        header = _header(section)
        assert header["model"] == records[name]["model"] == model
        assert header["provider"] == "openrouter"
        assert header["evidence_status"] == "synthetic_foundation"
        assert header["prompt_sha256"] == records[name]["prompt_sha256"]
        assert header["research_sha256"] == _digest(research)
        assert header["fep_actinf_sha256"] == _digest(foundation)
        assert section.read_text().endswith(f"# {name}\n\n{data['sections'][name]}")
        assert str(tmp_path) not in section.read_text()

    # An unrelated revision must not be reported as a product of these inputs.
    expected = set(path.parent.iterdir())
    stale = path.with_name("complete_curriculum_other.md")
    stale.write_text("Different source.")
    stale.with_suffix(".json").write_text('{"metadata":{"source_inputs":[]}}')
    good, bad, items = process_research_directory_detailed(
        None, research.parent, foundation, out, "reader", skip_existing=True
    )
    assert (good, bad) == (0, 0)
    assert items[0]["status"] == "skipped"
    assert set(map(Path, items[0]["output_paths"])) == expected
    research.write_text("Revised input.")
    assert (
        process_research_directory_detailed(
            None, research.parent, foundation, out, "reader", skip_existing=True
        )[1]
        == 1
    )

    with pytest.raises(ValueError, match="does not match section"):
        save_complete_curriculum(
            str(tmp_path / "changed"),
            "reader",
            {"Prior": "New material."},
            save_intermediate_results=True,
            metadata=data["metadata"],
        )
    assert not (tmp_path / "changed").exists()


def test_standalone_sections_do_not_inherit_unrelated_evidence(tmp_path: Path):
    output = save_complete_curriculum(
        str(tmp_path / "data/written_curriculums"),
        "reader",
        {"Prior": "Evidence is needed."},
        save_intermediate_results=True,
        metadata={"provider": "local", "evidence_status": "offline_fixture"},
    )
    (section,) = output.parent.glob("section_*.md")
    assert section.read_text() == "# Prior\n\nEvidence is needed."
    assert audit_artifacts(tmp_path)["unprovenanced"] == [section.relative_to(tmp_path).as_posix()]


@pytest.mark.parametrize("alter", ["research", "foundation"])
def test_changed_inputs_do_not_receive_a_fresh_generation_record(tmp_path: Path, alter: str):
    research, foundation = _inputs(tmp_path)
    out = tmp_path / "data/written_curriculums"

    def change_input(_request):
        (research if alter == "research" else foundation).write_text("New source")
        return "A sufficiently long section. " * 30

    with LocalCompletionServer(change_input) as server, server.client() as client:
        with pytest.raises(RuntimeError, match="changed"):
            process_research_file(
                client, str(research), str(foundation), str(out), model="local", max_retries=1
            )
    assert not out.exists()


@pytest.mark.parametrize("produce", [research_target_audience, analyze_domain])
def test_research_rejects_changed_inputs_before_writing(tmp_path: Path, produce):
    research, foundation = _inputs(tmp_path)
    out = tmp_path / "output"

    def change_input(_request):
        foundation.write_text("Different content")
        return "A response with a reference [1]."

    with LocalCompletionServer(change_input) as server, server.client() as client:
        with pytest.raises(ValueError, match="changed"):
            produce(client, str(research), str(foundation), str(out), model="local")
    assert not out.exists()


@pytest.mark.parametrize(
    "text",
    [
        "# Lesson\n\nAn example uses provider: local and synthetic_foundation.",
        "---\nprovider: local\nNo closing delimiter.",
        "---\nprovider: \n---\n# Lesson",
        "---\nprovider: a\nprovider: b\n---\n# Lesson",
        "---\nprovider: null\n---\n# Lesson",
        "---\nprovider: ''\n---\n# Lesson",
        "---\nprovider: # pending\n---\n# Lesson",
    ],
)
def test_filename_or_lesson_text_cannot_establish_provenance(tmp_path: Path, text: str):
    output = tmp_path / "data/written_curriculums"
    output.mkdir(parents=True)
    for name in ("lesson.md", "Synthetic_FEP-ActInf_copy.md"):
        (output / name).write_text(text)
    assert audit_artifacts(tmp_path)["summary"]["unprovenanced_count"] == 2


@pytest.mark.parametrize("keep_heading", [True, False])
def test_translation_records_fallback_model_and_parity_warnings(tmp_path: Path, keep_heading):
    curricula = tmp_path / "data/written_curriculums"
    source = curricula / "reader/complete_curriculum_1.md"
    source.parent.mkdir(parents=True)
    source.write_text("# Lesson\n\nReconsider a belief in light of an observation.")
    config = tmp_path / "data/config/languages.yaml"
    config.parent.mkdir()
    config.write_text("target_languages: [Spanish]\nscript_mappings: {}\n")
    text = "Reconsidera una creencia a la luz de una observación."
    responses = iter(["", ("# Lección\n\n" if keep_heading else "") + text])
    with LocalCompletionServer(lambda _body: next(responses)) as server, server.client() as client:
        good, bad, items = process_translations_detailed(
            client,
            str(curricula),
            str(tmp_path / "data/translated_curriculums"),
            ["Spanish"],
            model="first",
            fallback_models=("second",),
            max_retries=1,
        )
    assert (good, bad) == (1, 0)
    (item,) = items
    header = _header(Path(item["output_paths"][0]))
    assert header["model"] == item["provenance"]["records"][0]["model"] == "second"
    assert header["quality_status"] == ("passed" if keep_heading else "review_required")
    assert bool(item["provenance"]["quality"]["warnings"]) is not keep_heading
    report = review_artifacts(tmp_path)
    (translation,) = (r for r in report["artifacts"] if "translated_curriculums" in r["path"])
    assert translation["publication"] == ("valid" if keep_heading else "invalid")
    assert ("translated heading count differs from source" in translation["errors"]) != keep_heading


@pytest.mark.parametrize("change", ["body", "section", "missing", "invalid", "symlink"])
def test_changed_markdown_fails_validation_and_reuse(tmp_path: Path, change: str):
    from scripts.validate_outputs import validate_outputs

    research, foundation = _inputs(tmp_path)
    out = tmp_path / "data/written_curriculums"
    document = save_complete_curriculum(
        str(out),
        "reader",
        {"Prior": "A prior."},
        save_intermediate_results=True,
        metadata={
            "source_inputs": [
                {"label": "research", "sha256": _digest(research)},
                {"label": "fep_actinf", "sha256": _digest(foundation)},
            ],
            "provider": "local",
            "evidence_status": "offline_fixture",
        },
    )
    (section,) = document.parent.glob("section_*.md")
    record = document.with_suffix(".json")

    def reuse():
        return process_research_directory_detailed(
            None, research.parent, foundation, out, "reader", skip_existing=True
        )[2][0]["status"]

    assert reuse() == "skipped"
    assert validate_outputs(tmp_path, publication=True)["summary"]["invalid_count"] == 0
    if change == "missing":
        section.unlink()
    elif change == "invalid":
        data = json.loads(record.read_text())
        data["metadata"]["markdown_sha256"] = {"../other.md": "f" * 64}
        record.write_text(json.dumps(data))
    elif change == "symlink":
        external = section.rename(tmp_path / "external.md")
        section.symlink_to(external)
    else:
        target = document if change == "body" else section
        target.write_text(target.read_text() + "Later edit.")
    assert reuse() == "failed"
    for publication in (False, True):
        rows = validate_outputs(tmp_path, publication=publication)["files"]
        finding = next(row for row in rows if row["path"].endswith(record.name))
        assert not finding["valid"]
        assert any("Markdown" in error for error in finding["errors"])


def test_stage_uses_the_producer_identifier_and_the_recorded_inputs(tmp_path: Path):
    research, foundation = _inputs(tmp_path)
    research.rename(research.with_name("reader.one_research_1.md"))
    out = tmp_path / "data/written_curriculums"
    with LocalCompletionServer("A generated section. " * 50) as server, server.client() as client:
        good, bad, items = process_research_directory_detailed(
            client, research.parent, foundation, out, "reader", model="local"
        )
    assert (good, bad) == (1, 0)
    (produced,) = items
    assert produced["item_id"] == Path(produced["output_paths"][0]).parent.name == "reader-one"
    assert produced["provenance"]["inputs"] == produced["provenance"]["source_inputs"]
    _, failed, items = process_research_directory_detailed(
        None, research.parent, foundation, out, "reader", skip_existing=True
    )
    assert not failed and items[0]["status"] == "skipped"
    assert items[0]["output_paths"] == produced["output_paths"]
