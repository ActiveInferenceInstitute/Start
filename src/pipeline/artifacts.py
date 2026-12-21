"""Filesystem-backed run and artifact helpers.

The pipeline keeps each run inspectable on disk.  Final artifacts are written
atomically and manifests are persisted after every stage so a process can
resume without confusing partial output for a successful run.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.common.io import write_text


def has_visualization_lists(payload: object) -> bool:
    """Check container types before inventory and validation iterate manifest records."""

    return (
        isinstance(payload, dict)
        and isinstance(payload.get("inputs"), list)
        and isinstance(payload.get("artifacts"), list)
    )


def verified_visualization_artifacts(
    payload: Any, *, output_root: Path, input_root: Path | None
) -> dict[str, str]:
    """Return relative output digests only after the whole declared bundle passes.

    The producer's saved input_root is descriptive and may name a different
    computer. Only a caller can supply a trusted curriculum directory. With
    no input_root, check input declarations but do not read their files.
    """

    if not has_visualization_lists(payload):
        raise ValueError("visualization manifest requires input and artifact lists")
    if payload.get("kind") != "visualization_bundle" or payload.get("schema_version") != "1.0":
        raise ValueError("visualization manifest has an invalid kind or schema_version")

    def verify(group: str, directory: Path | None) -> dict[str, str]:
        records = payload[group]
        if not records:
            raise ValueError(f"visualization manifest requires nonempty {group}")
        hashes: dict[str, str] = {}
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("path"), str):
                raise ValueError(f"visualization manifest contains an invalid {group} record")
            path = record["path"]
            relative = Path(path)
            if (
                not relative.parts
                or relative.anchor
                or ".." in relative.parts
                or relative.as_posix() != path
                or "\\" in path
                or "\x00" in path
                or path in hashes
            ):
                raise ValueError(f"visualization manifest unsafe or repeated {group} path: {path}")
            expected = record.get("sha256")
            if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
                raise ValueError(f"visualization manifest invalid SHA-256: {path}")
            hashes[path] = expected
            if directory is None:
                continue
            file = directory
            for part in relative.parts:
                if file.is_symlink():
                    raise ValueError(f"visualization manifest symlink boundary: {path}")
                file = file / part
            if file.is_symlink() or not file.is_file():
                raise ValueError(f"visualization manifest missing or linked {group} file: {path}")
            if sha256_file(file) != expected:
                raise ValueError(f"visualization manifest {group} hash mismatch: {path}")
            if "size_bytes" in record and (
                type(record["size_bytes"]) is not int or record["size_bytes"] != file.stat().st_size
            ):
                raise ValueError(f"visualization manifest size mismatch: {path}")
        return hashes

    verify("inputs", input_root)
    return verify("artifacts", output_root)


def utc_now() -> str:
    """Return an ISO-8601 UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def sha256_bytes(value: bytes) -> str:
    """Return the SHA-256 digest for bytes."""

    return hashlib.sha256(value).hexdigest()


def sha256_text(value: str) -> str:
    """Return the SHA-256 digest for UTF-8 text."""

    return sha256_bytes(value.encode("utf-8"))


def sha256_file(path: Path) -> str:
    """Hash a file without loading the complete file into memory."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified_markdown_paths(record: Path, hashes: object) -> list[Path]:
    """Check the Markdown members named by a research or curriculum JSON record."""
    main = record.with_suffix(".md")
    if not isinstance(hashes, dict) or main.name not in hashes:
        raise ValueError("Markdown bundle must include the matching document")
    timestamp = record.stem.removeprefix("complete_curriculum_")
    for name, digest in hashes.items():
        if name != main.name and not (
            timestamp != record.stem
            and isinstance(name, str)
            and name.startswith("section_")
            and name.endswith(f"_{timestamp}.md")
            and Path(name).name == name
            and "\\" not in name
            and "\x00" not in name
        ):
            raise ValueError(f"Invalid Markdown bundle member: {name}")
        path = record.parent / name
        if path.is_symlink() or not path.is_file() or sha256_file(path) != digest:
            raise ValueError(f"Missing, linked or changed Markdown bundle member: {name}")
    return [main, *(record.parent / name for name in sorted(hashes) if name != main.name)]


def safe_run_id(value: str) -> str:
    """Normalize a run identifier to one safe filesystem component."""

    normalized = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip(".-")
    if not normalized:
        raise ValueError("run_id cannot be empty")
    return normalized[:120]


def create_run_directory(root: Path | str, run_id: str) -> Path:
    """Create and return ``root/run_id`` without following a symlink root."""

    raw_base = Path(root).expanduser()
    if raw_base.exists() and raw_base.is_symlink():
        raise ValueError(f"run root cannot be a symlink: {raw_base}")
    base = raw_base.resolve()
    run_dir = base / safe_run_id(run_id)
    if run_dir.exists() and run_dir.is_symlink():
        raise ValueError(f"run directory cannot be a symlink: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def write_json_atomic(path: Path | str, payload: dict[str, Any]) -> Path:
    """Serialize and atomically publish a JSON document."""

    content = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    return write_text(path, content)


def write_stage_checkpoint(run_dir: Path | str, stage_name: str, payload: dict[str, Any]) -> Path:
    """Persist a stage checkpoint under a safe stage-specific directory."""

    safe_stage = safe_run_id(stage_name)
    stage_dir = Path(run_dir) / "stages" / safe_stage
    stage_dir.mkdir(parents=True, exist_ok=True)
    return write_json_atomic(stage_dir / "checkpoint.json", payload)


def read_json(path: Path | str) -> dict[str, Any]:
    """Read a JSON object and reject non-object payloads."""

    with Path(path).open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"JSON document must contain an object: {path}")
    return payload
