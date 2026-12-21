"""Canonical filesystem stage helpers shared by CLI and workflow entrypoints."""

from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from src.common.io import read_text
from src.common.logging_utils import setup_logging
from src.config.schemas import stable_identifier
from src.perplexity.clients import RequestLimiter
from src.perplexity.curriculum import process_research_file
from src.pipeline.artifacts import verified_markdown_paths
from src.pipeline.provenance import file_input_record


def get_research_files(research_dir: Path, pattern: str = "*_research_*") -> list[Path]:
    if not research_dir.exists():
        return []
    files = [
        path for suffix in (".json", ".md") for path in research_dir.glob(f"{pattern}{suffix}")
    ]
    unique: dict[str, Path] = {}
    for path in sorted(
        (path for path in files if not path.name.startswith("not_research")),
        key=lambda candidate: (candidate.stem, candidate.suffix != ".json", candidate.name),
    ):
        # Domain research is published as a JSON/Markdown bundle.  Process
        # that bundle once, preferring JSON because it carries structured
        # metadata and the Markdown file remains available for review.
        unique.setdefault(path.stem, path)
    return sorted(unique.values())


def process_research_directory_detailed(
    client: Any,
    research_dir: Path,
    fep_actinf_file: Path,
    output_dir: Path,
    dir_type: str,
    *,
    skip_existing: bool = False,
    max_concurrent: int = 1,
    limiter: RequestLimiter | None = None,
    cancellation_event: threading.Event | None = None,
    **generation_options: Any,
) -> tuple[int, int, list[dict[str, Any]]]:
    """Process research inputs and retain item-level outputs and telemetry."""

    logger = setup_logging()

    def artifact_paths_for(curriculum_path: Path, metadata: dict[str, Any]) -> list[str]:
        """Return the complete atomic bundle for one curriculum timestamp."""

        paths = [curriculum_path]
        sibling_json = curriculum_path.with_suffix(".json")
        if "markdown_sha256" in metadata:
            members = verified_markdown_paths(sibling_json, metadata["markdown_sha256"])
            return [str(curriculum_path), str(sibling_json), *(str(path) for path in members[1:])]
        if sibling_json.is_file():
            paths.append(sibling_json)
        prefix = "complete_curriculum_"
        timestamp = curriculum_path.stem.removeprefix(prefix)
        if timestamp:
            paths.extend(sorted(curriculum_path.parent.glob(f"section_*_{timestamp}.md")))
        return [str(path) for path in dict.fromkeys(paths)]

    def reusable_paths(curriculum: Path, source_hash: str, fep_hash: str) -> list[str]:
        """Return just the verified members of a matching curriculum revision."""
        if curriculum.is_symlink() or not curriculum.is_file():
            return []
        json_path = curriculum.with_suffix(".json")
        if not json_path.is_file() or json_path.is_symlink():
            return []
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return []
        metadata = payload.get("metadata") if isinstance(payload, dict) else None
        if not isinstance(metadata, dict):
            return []
        # The generator writes source_inputs. Older manifests used inputs.
        expected = {"research": source_hash, "fep_actinf": fep_hash}
        keys = {"source_inputs", "inputs"} & metadata.keys()
        for key in keys:
            inputs = metadata[key]
            if not isinstance(inputs, list) or not all(isinstance(item, dict) for item in inputs):
                return []
            for label, digest in expected.items():
                matches = [item.get("sha256") for item in inputs if item.get("label") == label]
                if matches != [digest]:
                    return []
        if not keys or ("source_inputs" in keys and "markdown_sha256" not in metadata):
            return []
        try:
            return artifact_paths_for(curriculum, metadata)
        except (OSError, ValueError):
            return []

    if max_concurrent < 1:
        raise ValueError("max_concurrent must be at least one")
    if not research_dir.exists() or not fep_actinf_file.exists():
        files = get_research_files(research_dir)
        return (
            0,
            len(files),
            [
                {
                    "item_id": stable_identifier(path.stem.split("_research_", 1)[0]),
                    "status": "failed",
                    "errors": [f"missing {dir_type} research input or foundation file"],
                    "input_hashes": {},
                }
                for path in files
            ],
        )
    active: list[Path] = []
    skipped: list[dict[str, Any]] = []
    for path in get_research_files(research_dir):
        item_id = stable_identifier(path.stem.split("_research_", 1)[0])
        source_hash = file_input_record(path, label="research")["sha256"]
        fep_hash = file_input_record(fep_actinf_file, label="fep_actinf")["sha256"]
        existing = []
        if skip_existing:
            existing = [
                output
                for candidate in sorted((output_dir / item_id).glob("complete_curriculum_*.md"))
                for output in reusable_paths(candidate, source_hash, fep_hash)
            ]
        if existing:
            skipped.append(
                {
                    "item_id": item_id,
                    "status": "skipped",
                    "output_paths": existing,
                    "provenance": {"mode": "existing_output"},
                    "input_hashes": {"research": source_hash, "fep_actinf": fep_hash},
                }
            )
        elif path.stat().st_size > 0:
            active.append(path)
        else:
            skipped.append(
                {
                    "item_id": item_id,
                    "status": "failed",
                    "errors": ["research input is empty"],
                    "input_hashes": {"research": source_hash, "fep_actinf": fep_hash},
                }
            )

    def process(path: Path) -> dict[str, Any]:
        item_id = stable_identifier(path.stem.split("_research_", 1)[0])
        try:
            if cancellation_event is not None and cancellation_event.is_set():
                return {
                    "item_id": item_id,
                    "status": "failed",
                    "errors": ["run cancelled before provider request"],
                    "input_hashes": {
                        "research": file_input_record(path, label="research")["sha256"]
                    },
                }
            inputs = [
                file_input_record(path, label="research"),
                file_input_record(fep_actinf_file, label="fep_actinf"),
            ]
            output_path = process_research_file(
                client,
                str(path),
                str(fep_actinf_file),
                str(output_dir),
                **generation_options,
                limiter=limiter,
                cancellation_event=cancellation_event,
            )
            logger.info("Processed %s research item %s", dir_type, item_id)
            if output_path is None:
                raise ValueError("processing completed without publishing an output")
            json_path = Path(output_path).with_suffix(".json")
            provenance: dict[str, Any] = {"inputs": inputs}
            usage: dict[str, Any] = {}
            if json_path.is_file():
                try:
                    payload = json.loads(json_path.read_text(encoding="utf-8"))
                    metadata = payload.get("metadata", {})
                    if isinstance(metadata, dict):
                        if metadata.get("source_inputs", inputs) != inputs:
                            raise ValueError("Generated curriculum has conflicting source inputs")
                        provenance.update(metadata)
                        usage = dict(metadata.get("usage", {}))
                except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                    provenance["metadata_warning"] = "published metadata could not be parsed"
            return {
                "item_id": item_id,
                "status": "success",
                "output_paths": artifact_paths_for(Path(output_path), provenance),
                "provenance": provenance,
                "usage": usage,
                "input_hashes": {row["label"]: row["sha256"] for row in inputs},
            }
        except Exception as exc:
            logger.error("Failed %s research item %s: %s", dir_type, item_id, exc)
            return {"item_id": item_id, "status": "failed", "errors": [str(exc)]}

    with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
        outcomes = list(executor.map(process, active))
    items = [*outcomes, *skipped]
    successes = sum(item.get("status") == "success" for item in items)
    failures = sum(item.get("status") == "failed" for item in items)
    return successes, failures, items


def read_curriculum_inputs(curriculum_dir: Path) -> list[tuple[str, str, Path]]:
    """Return stable item IDs, content, and source paths for visualization/translation."""

    records = []
    for path in sorted(curriculum_dir.glob("*/complete_curriculum_*.md")):
        content = read_text(path)
        if content.strip():
            records.append((path.parent.name, content, path))
    return records
