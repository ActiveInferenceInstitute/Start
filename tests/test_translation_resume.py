"""Verify local translation, interruption and recovery from historical output files."""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path

import pytest
from fixtures import LocalCompletionServer

from src.perplexity.translation import (
    generate_translation_prompt,
    process_translations_detailed,
    save_translation,
    split_content_into_chunks,
    translate_curriculum_result,
)

SOURCE = "# Beliefs\n\nPrior probabilities can change after new observations."
TRANSLATED = "Las probabilidades previas pueden cambiar con nuevas observaciones."
DIGEST = hashlib.sha256(SOURCE.encode()).hexdigest()


@pytest.fixture
def curricula(tmp_path: Path) -> Path:
    directory = tmp_path / "curricula"
    reader = directory / "reader"
    reader.mkdir(parents=True)
    (reader / "complete_curriculum_1.md").write_text(SOURCE, encoding="utf-8")
    (reader / "complete_curriculum_empty.md").write_text("  \n", encoding="utf-8")
    return directory


def stored(output: Path, version: str, digest: str | None) -> Path:
    path = output / "spanish" / f"reader_curriculum_spanish_{version}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    field = "" if digest is None else f"source_sha256: {digest}\n"
    path.write_text(f"---\nlanguage: Spanish\n{field}---\n\n{TRANSLATED}", encoding="utf-8")
    return path


@pytest.mark.parametrize("current, previous", [("a", "b"), ("b", "a")])
def test_skip_reports_only_matching_translations(curricula, tmp_path, current, previous):
    output = tmp_path / "out"
    stale = stored(output, previous, "0" * 64)
    fresh = stored(output, current, DIGEST)
    legacy = stored(output, "legacy", None)
    before = {p: p.read_bytes() for p in (stale, fresh, legacy)}
    good, bad, items = process_translations_detailed(None, str(curricula), str(output), ["Spanish"])
    assert (good, bad) == (0, 0)
    assert len(items) == 1
    assert items[0]["status"] == "skipped"
    assert items[0]["input_hashes"] == {"source": DIGEST}
    assert items[0]["output_paths"] == [str(fresh)]
    assert all(path.read_bytes() == content for path, content in before.items())


@pytest.mark.parametrize("digest", [None, ""])
def test_legacy_translation_keeps_skip_policy(curricula, tmp_path, digest):
    output = tmp_path / "out"
    legacy = stored(output, "legacy", digest)
    with legacy.open("a", encoding="utf-8") as stream:
        stream.write("\nsource_sha256: example in lesson text\n")
    good, bad, items = process_translations_detailed(None, str(curricula), str(output), ["Spanish"])
    assert (good, bad) == (0, 0)
    assert items[0]["output_paths"] == [str(legacy)]
    assert items[0]["provenance"]["mode"] == "existing_output"


def test_changed_source_regenerates_once_then_reuses_the_matching_version(curricula, tmp_path):
    output = tmp_path / "out"
    stale = stored(output, "old", "0" * 64)
    legacy = stored(output, "legacy", None)
    unreadable = stored(output, "partial", None)
    unreadable.write_bytes(b"\xff")
    previous = {p: p.read_bytes() for p in (stale, legacy, unreadable)}
    with LocalCompletionServer(TRANSLATED) as server, server.client() as client:
        good, bad, items = process_translations_detailed(
            client, str(curricula), str(output), ["Spanish"], model="local", max_retries=1
        )
    assert (good, bad) == (1, 0)
    [saved] = map(Path, items[0]["output_paths"])
    assert f"source_sha256: {DIGEST}" in saved.read_text(encoding="utf-8")
    assert saved.read_text(encoding="utf-8").endswith(TRANSLATED)
    good, bad, items = process_translations_detailed(None, str(curricula), str(output), ["Spanish"])
    assert (good, bad) == (0, 0)
    assert items[0]["output_paths"] == [str(saved)]
    assert all(p.read_bytes() == data for p, data in previous.items())


def test_cancel_between_chunks_never_publishes_a_partial_translation(curricula, tmp_path):
    output = tmp_path / "out"
    previous = stored(output, "old", DIGEST)
    original = previous.read_bytes()
    stop = threading.Event()
    requests = []

    def interrupt(payload):
        requests.append(payload["model"])
        stop.set()
        return TRANSLATED

    with LocalCompletionServer(interrupt) as server, server.client() as client:
        good, bad, items = process_translations_detailed(
            client,
            str(curricula),
            str(output),
            ["Spanish"],
            model="local",
            skip_existing=False,
            max_chunk_size=12,
            cancellation_event=stop,
        )
    assert requests == ["local"]
    assert (good, bad) == (0, 1)
    [item] = items
    assert item["status"] == "failed" and item["item_id"] == "reader:spanish"
    assert item["input_hashes"] == {"source": DIGEST}
    assert "cancelled" in item["errors"][0]
    assert "output_paths" not in item
    assert list(output.rglob("*.md")) == [previous]
    assert previous.read_bytes() == original


@pytest.mark.parametrize(
    "languages,workers,reason",
    [
        ([], 1, "non-empty list"),
        (["Spanish", " "], 1, "non-empty strings"),
        (["Spanish", "SPANISH"], 1, "duplicate"),
        (["Spanish"], 0, "max_concurrent"),
    ],
)
def test_bad_batch_options_rejected_before_file_access(tmp_path, languages, workers, reason):
    with pytest.raises(ValueError, match=reason):
        process_translations_detailed(
            None, str(tmp_path), str(tmp_path), languages, max_concurrent=workers
        )
    assert not list(tmp_path.iterdir())


def test_blank_inputs_rejected_before_creating_files_or_contacting_provider(tmp_path):
    with pytest.raises(ValueError, match="client"):
        translate_curriculum_result(None, SOURCE, "Spanish")
    with LocalCompletionServer(TRANSLATED) as server, server.client() as client:
        for content, language, field in [(" ", "Spanish", "content"), (SOURCE, "", "language")]:
            with pytest.raises(ValueError, match=field):
                generate_translation_prompt(content, language)
            with pytest.raises(ValueError, match=field):
                translate_curriculum_result(client, content, language)
    with pytest.raises(ValueError, match="entity_name"):
        save_translation(str(tmp_path), " ", "Spanish", TRANSLATED)
    with pytest.raises(ValueError, match="language"):
        save_translation(str(tmp_path), "reader", " ", TRANSLATED)
    assert not list(tmp_path.iterdir())


def test_rejects_mislabeled_and_wrong_script_responses():
    payload = json.dumps(
        {
            "schema_version": "1.0",
            "kind": "translation",
            "target_language": "Spanish",
            "content": TRANSLATED,
            "citations": [],
        }
    )
    with LocalCompletionServer(payload) as server, server.client() as client:
        with pytest.raises(ValueError, match="target_language"):
            translate_curriculum_result(
                client, SOURCE, "Japanese", model="local", strict_schema=True
            )
    with LocalCompletionServer(TRANSLATED) as server, server.client() as client:
        with pytest.raises(ValueError, match="expected Standard Japanese script"):
            translate_curriculum_result(client, SOURCE, "Japanese", model="local")


def test_oversized_section_wraps_lines_without_dropping_content():
    content = "first\nsecond\n012345678901\nend"
    chunks = split_content_into_chunks(content, 9)
    assert "".join(chunks) == content
    assert all(0 < len(chunk) <= 9 for chunk in chunks)
    assert split_content_into_chunks("# A\nx\n# B\ny", 30) == ["# A\nx\n\n# B\ny"]


@pytest.mark.parametrize("damage", ["duplicate", "indented", "unclosed", "linked", "long"])
def test_bad_source_claims_do_not_reuse_a_translation(curricula, tmp_path, damage):
    output = tmp_path / "out"
    path = stored(output, "previous", DIGEST)
    text = path.read_text()
    if damage == "duplicate":
        text = text.replace(DIGEST, DIGEST + "\nsource_sha256: other")
    elif damage == "indented":
        text = text.replace("source_sha256:", "  source_sha256:")
    elif damage == "unclosed":
        text = text.replace("\n---\n", "\n")
    elif damage == "long":
        text = text.replace(DIGEST, "0" * 64).replace("Spanish", "Spanish\nnote: " + "x" * 4050)
    path.write_text(text)
    if damage == "linked":
        path.symlink_to(path.rename(tmp_path / "external.md"))
    # No client is available to regenerate this translation.
    good, bad, items = process_translations_detailed(None, str(curricula), str(output), ["Spanish"])
    assert (good, bad) == (0, 1)
    assert items[0]["status"] == "failed"
    assert path.read_text() == text


def test_translation_cannot_claim_an_input_replaced_during_generation(curricula, tmp_path):
    output = tmp_path / "out"

    def revise_source(_body):
        (curricula / "reader/complete_curriculum_1.md").write_text("Revised source.")
        return TRANSLATED

    with LocalCompletionServer(revise_source) as server, server.client() as client:
        good, bad, items = process_translations_detailed(
            client, str(curricula), str(output), ["Spanish"], model="local", max_retries=1
        )
    assert (good, bad) == (0, 1)
    assert "changed" in items[0]["errors"][0]
    assert not output.exists()
