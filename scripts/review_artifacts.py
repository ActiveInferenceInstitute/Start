"""Join a read-only inventory to publication findings for human review.

The review is diagnostic. It cannot authorize retention, removal or publication.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.audit_artifacts import DEFAULT_ROOTS, audit_artifacts
from scripts.validate_outputs import ROOTS, validate_outputs
from src.pipeline.artifacts import sha256_file


def _index(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = {item["path"]: item for item in report["files"]}
    if len(rows) != len(report["files"]) or len(rows) != report["summary"]["file_count"]:
        raise ValueError("Inconsistent or duplicate artifact paths")
    return rows


def combine_reports(audit: dict[str, Any], validation: dict[str, Any]) -> dict[str, Any]:
    """Join the two scans by path, preserving every independent review signal."""
    if audit["errors"]:
        raise ValueError("Inventory failed: " + ", ".join(audit["errors"]))
    if not validation["publication_mode"]:
        raise ValueError("Use publication-mode validation for artifact review")
    files = _index(audit)
    findings = _index(validation)
    if not files:
        raise ValueError("No artifacts found under the supplied root")
    assessed_roots = tuple(f"{root}/" for root in ROOTS)
    expected = {path for path in files if path.startswith(assessed_roots)}
    if expected != findings.keys():
        raise ValueError("Inventory and publication scans disagree about the assessed paths")

    duplicates = {path for group in audit["duplicate_groups"] for path in group}
    rows = []
    for path, record in sorted(files.items()):
        finding = findings.get(path)
        publication = "unassessed"
        if finding is not None:
            publication = "valid" if finding["valid"] else "invalid"
        warnings = finding["warnings"] if finding else []
        # One primary bucket per path for totals. Keep overlapping findings on the row.
        if publication != "valid":
            review = publication
        elif warnings:
            review = "warning"
        elif path in duplicates:
            review = "duplicate"
        elif not record["has_provenance"]:
            review = "missing_provenance"
        else:
            review = "other"
        rows.append(
            {
                **record,
                "publication": publication,
                "errors": finding["errors"] if finding else [],
                "warnings": warnings,
                "duplicate_group": record["sha256"] if path in duplicates else None,
                "review": review,
            }
        )
    return {
        "schema_version": "1.0",
        "kind": "artifact_review",
        "summary": {
            "total": len(rows),
            "by_review": dict(Counter(row["review"] for row in rows)),
            "without_provenance": sum(not row["has_provenance"] for row in rows),
            "with_warnings": sum(bool(row["warnings"]) for row in rows),
            "duplicate_groups": len(audit["duplicate_groups"]),
        },
        "artifacts": rows,
    }


def _language_sources(root: Path) -> dict[str, str]:
    sources = {}
    for relative in ("data/config/languages.yaml", "data/config/languages.md"):
        path = root / relative
        if path.is_symlink():
            raise ValueError(f"Refusing symlink language source {relative}")
        if path.is_file():
            sources[relative] = sha256_file(path)
    return sources


def review_artifacts(root: Path) -> dict[str, Any]:
    """Require matching inventories before and after publication validation."""
    root = root.expanduser().resolve()
    for subtree in ("data", "data/config", *DEFAULT_ROOTS):
        if (root / subtree).is_symlink():
            raise ValueError(f"Refusing symlink root {subtree}")
    configuration = _language_sources(root)
    first = audit_artifacts(root)
    if first["errors"]:
        raise ValueError("Inventory failed: " + ", ".join(first["errors"]))
    validation = validate_outputs(root, publication=True)
    if audit_artifacts(root) != first or _language_sources(root) != configuration:
        raise ValueError("Inventory changed during validation. Retry on a stable checkout.")
    return {**combine_reports(first, validation), "configuration": configuration}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", help="Print all review rows")
    args = parser.parse_args(argv)
    try:
        review = review_artifacts(args.root)
    except (OSError, ValueError) as exc:
        print(f"Review failed: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(review, indent=2, sort_keys=True))
    else:
        summary = review["summary"]
        print(f"Reviewed {summary['total']} artifacts. No retention or release decision.")
        for key, count in sorted(summary["by_review"].items()):
            print(f"{key}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
