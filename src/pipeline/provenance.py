"""Small, deterministic helpers for artifact provenance metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .artifacts import sha256_bytes, sha256_file, sha256_text, utc_now


def input_record(value: str, *, label: str, path: str | None = None) -> dict[str, Any]:
    """Describe a text input without storing its complete contents in metadata."""

    record: dict[str, Any] = {
        "label": label,
        "sha256": sha256_text(value),
        "size_bytes": len(value.encode("utf-8")),
    }
    if path:
        record["path"] = str(Path(path))
    return record


def file_input_record(path: str | Path, *, label: str) -> dict[str, Any]:
    """Describe a file input by digest and size."""

    file_path = Path(path)
    return {
        "label": label,
        "path": str(file_path),
        "sha256": sha256_file(file_path),
        "size_bytes": file_path.stat().st_size,
    }


def read_generation_input(
    value: str, *, label: str, file_required: bool = False
) -> tuple[str, dict[str, Any]]:
    """Read once, hashing the original bytes before normalizing text for the prompt."""
    path = Path(value)
    if not file_required:
        try:
            is_file = path.is_file()
        except (OSError, ValueError):
            # Inline descriptions can exceed the filesystem's path length limit.
            is_file = False
        if not is_file:
            return value, input_record(value, label=label)
    if path.is_symlink():
        raise ValueError(f"Refusing to read through symlink: {path}")
    raw = path.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return text, {
        "label": label,
        "path": str(path),
        "sha256": sha256_bytes(raw),
        "size_bytes": len(raw),
    }


def verify_generation_inputs(inputs: list[dict[str, Any]]) -> None:
    """Refuse to publish a response against a revised research input."""
    for record in inputs:
        if "path" in record:
            path = Path(record["path"])
            if path.is_symlink() or not path.is_file() or sha256_file(path) != record["sha256"]:
                raise ValueError(f"{record['label']} input changed during generation")


def generation_frontmatter(record: dict[str, Any]) -> str:
    """Expose request identities and digests without copying local paths or prompts."""
    fields: dict[str, Any] = {
        key: record[key]
        for key in (
            "evidence_status",
            "provider",
            "model",
            "prompt_sha256",
            "model_curriculum",
            "prompt_sha256_curriculum",
        )
        if key in record
    }
    for item in record["inputs"]:
        fields[f"{item['label']}_sha256"] = item["sha256"]
    return "---\n" + yaml.safe_dump(fields, sort_keys=False) + "---\n\n"


def markdown_metadata(text: str, *, allow_blank_legacy_source: bool = False) -> dict[str, str]:
    """Read top-level fields from a closed START header, ignoring examples in the body."""
    if text.partition("\n")[0].strip() != "---":
        return {}
    fields: dict[str, str] = {}
    source_claims: list[str | None] = []
    for line in text.splitlines()[1:]:
        if line.strip() == "---":
            # Resume permits one empty historical field. Publication requires a digest.
            if source_claims and not (allow_blank_legacy_source and source_claims == [""]):
                fields["source_sha256"] = (
                    (source_claims[0] or "") if len(source_claims) == 1 else ""
                )
            return fields
        key, separator, value = line.partition(":")
        if not separator:
            continue
        key, value = key.strip(), value.strip()
        if key == "source_sha256":
            source_claims.append(None if line[0].isspace() else value)
        elif not line[0].isspace():
            if key in {"evidence_status", "provider", "provenance"}:
                if value.startswith("#") or value.casefold() in {"null", "~", "''", '""'}:
                    value = ""
            # Duplicate declarations are ambiguous, even when they agree.
            fields[key] = "" if key in fields else value
    # Preserve an invalid source claim so translations cannot fall back to a newer text.
    return {"source_sha256": ""} if source_claims else {}


def generation_metadata(
    *,
    provider: str,
    model: str,
    prompt_name: str,
    prompt: str,
    evidence_status: str,
    inputs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a portable metadata block for generated content."""

    return {
        "provider": provider,
        "model": model,
        "prompt_name": prompt_name,
        "prompt_sha256": sha256_text(prompt),
        "evidence_status": evidence_status,
        "generated_at": utc_now(),
        "inputs": inputs,
    }
