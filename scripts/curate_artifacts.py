"""Plan and apply explicitly reviewed generated-artifact curation.

The command is intentionally conservative: it never mutates artifacts during
planning, requires an allow-list of retained paths, verifies the audit hashes
again immediately before mutation, and refuses symlink or out-of-root paths.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

from src.common.io import ensure_directory, path_within, write_json
from src.pipeline.artifacts import sha256_file


def _unique_review_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("review manifest contains duplicate fields in keep instructions")
    return fields


def _load_keep(path: Path) -> set[str]:
    payload = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_review_fields)
    values: Any
    if isinstance(payload, list):
        values = payload
    elif isinstance(payload, dict):
        keys = {"keep", "retained"}.intersection(payload)
        if len(keys) != 1:
            raise ValueError("review manifest requires exactly one keep or retained list")
        values = payload[keys.pop()]
    else:
        raise ValueError("review manifest must be a JSON list or an object with a keep list")
    if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
        raise ValueError("review manifest keep must be a list of path strings")
    return {Path(value).as_posix() for value in values}


def _load_audit(path: Path) -> tuple[Path, list[dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("files"), list):
        raise ValueError("audit manifest must contain a files list")
    root = path.parent.parent.parent if path.parent.name == "artifact-manifests" else path.parent
    declared_root = payload.get("root")
    if isinstance(declared_root, str):
        root = Path(declared_root).expanduser()
    if payload.get("errors") or not all(isinstance(row, dict) for row in payload["files"]):
        raise ValueError("audit manifest contains errors or invalid records")
    return root.resolve(), payload["files"]


def _safe_record_path(root: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != relative:
        raise ValueError(f"Invalid relative artifact path: {relative}")
    candidate = root / relative
    if candidate.is_symlink() or any(parent.is_symlink() for parent in candidate.parents):
        raise ValueError(f"Refusing symlink artifact path: {relative}")
    resolved = candidate.resolve()
    if not path_within(resolved, root) or resolved == root:
        raise ValueError(f"Artifact path is outside the audit root: {relative}")
    return resolved


def plan_curation(
    audit_manifest: Path,
    review_manifest: Path,
    *,
    only_duplicates: bool = False,
) -> dict[str, Any]:
    root, records = _load_audit(audit_manifest.expanduser().resolve())
    keep = _load_keep(review_manifest.expanduser().resolve())
    by_path = {
        str(record.get("path")): record
        for record in records
        if isinstance(record.get("path"), str) and record.get("sha256")
    }
    if len(by_path) != len(records):
        raise ValueError("audit manifest contains invalid or duplicate artifact records")
    duplicate_paths: set[str] = set()
    if only_duplicates:
        by_hash: dict[str, list[str]] = {}
        for path, record in by_path.items():
            by_hash.setdefault(str(record["sha256"]), []).append(path)
        duplicate_paths = {path for paths in by_hash.values() if len(paths) > 1 for path in paths}

    unknown_keep = sorted(keep - set(by_path))
    retained = sorted(keep & by_path.keys())
    candidates = []
    for relative, record in sorted(by_path.items()):
        if relative in keep or (only_duplicates and relative not in duplicate_paths):
            continue
        candidates.append(
            {
                "path": relative,
                "sha256": str(record["sha256"]),
                "size_bytes": int(record.get("size_bytes", 0)),
                "action": "archive",
            }
        )
    return {
        "schema_version": "1.0",
        "root": str(root),
        "audit_manifest": str(audit_manifest.expanduser().resolve()),
        "review_manifest": str(review_manifest.expanduser().resolve()),
        "only_duplicates": only_duplicates,
        "retained_count": len(retained),
        "retained_hashes": {path: by_path[path]["sha256"] for path in retained},
        "unknown_retained_paths": unknown_keep,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }


def _verified_source(root: Path, relative: str, digest: str) -> Path:
    source = _safe_record_path(root, relative)
    if not source.is_file():
        raise FileNotFoundError(f"Audited artifact is missing: {relative}")
    if sha256_file(source) != digest:
        raise ValueError(f"Artifact changed since audit: {relative}")
    return source


def _archive_destination(archive_root: Path, relative: str) -> Path:
    destination = _safe_record_path(archive_root, relative)
    if destination.exists():
        raise FileExistsError(f"Archive destination already exists: {destination}")
    if any(parent.exists() and not parent.is_dir() for parent in destination.parents):
        raise NotADirectoryError(f"Archive path is blocked: {destination}")
    return destination


def apply_curation(plan: dict[str, Any], *, archive_dir: Path | None, remove: bool) -> list[str]:
    """Preflight the reviewed batch, then recheck each candidate at mutation time."""
    if plan.get("unknown_retained_paths"):
        raise ValueError("review manifest contains paths that are absent from the audit manifest")
    current = plan_curation(
        Path(plan["audit_manifest"]),
        Path(plan["review_manifest"]),
        only_duplicates=plan["only_duplicates"],
    )
    if any(plan.get(key) != value for key, value in current.items()):
        raise ValueError("Curation plan no longer matches the audit and review manifests")
    root = Path(current["root"])
    if remove == (archive_dir is not None):
        raise ValueError("mutation requires exactly one of --archive-dir or explicit --remove")
    archive_root = None
    if archive_dir is not None:
        archive_root = archive_dir.expanduser().absolute()
        if path_within(archive_root, root) or not path_within(archive_root, root.parent):
            raise ValueError("archive directory must be outside the audited data root")

    # A late mismatch must not cause an earlier candidate to be moved or removed.
    # Recheck retained bytes too: they can be the only copy left after curation.
    for relative, digest in current["retained_hashes"].items():
        _verified_source(root, relative, digest)
    for record in current["candidates"]:
        _verified_source(root, record["path"], record["sha256"])
        if archive_root is not None:
            _archive_destination(archive_root, record["path"])

    changed: list[str] = []
    for record in current["candidates"]:
        relative = record["path"]
        source = _verified_source(root, relative, record["sha256"])
        if remove:
            source.unlink()
        else:
            assert archive_root is not None
            destination = _archive_destination(archive_root, relative)
            ensure_directory(destination.parent)
            shutil.move(str(source), str(destination))
        changed.append(relative)
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Artifact audit JSON")
    parser.add_argument(
        "--keep", type=Path, required=True, help="Reviewed JSON list or object of retained paths"
    )
    parser.add_argument("--archive-dir", type=Path, help="Move candidates beneath this directory")
    parser.add_argument(
        "--remove", action="store_true", help="Permanently remove candidates after hash checks"
    )
    parser.add_argument(
        "--only-duplicates", action="store_true", help="Plan only duplicate-content candidates"
    )
    parser.add_argument("--apply", action="store_true", help="Apply the reviewed plan")
    parser.add_argument("--write-plan", type=Path, help="Write the plan JSON to this path")
    parser.add_argument("--json", action="store_true", help="Print the plan/result JSON")
    args = parser.parse_args(argv)
    if args.remove and args.archive_dir:
        parser.error("--remove and --archive-dir are mutually exclusive")
    plan = plan_curation(args.manifest, args.keep, only_duplicates=args.only_duplicates)
    if args.apply:
        plan["applied"] = True
        plan["changed"] = apply_curation(plan, archive_dir=args.archive_dir, remove=args.remove)
    else:
        plan["applied"] = False
        plan["changed"] = []
    if args.write_plan:
        write_json(args.write_plan, plan)
    if args.json:
        print(json.dumps(plan, indent=2, sort_keys=True))
    else:
        mode = "applied" if args.apply else "planned"
        print(
            f"Curation {mode}: {plan['candidate_count']} candidates, "
            f"{len(plan['changed'])} changed"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
