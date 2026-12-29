# Operations and Release Evidence

START uses the filesystem as its operational record. This keeps the current
single-user scope inspectable without introducing a database.

## Run records

Each canonical run lives below the configured curriculum `.runs` directory and
contains a manifest plus stage checkpoints. The manifest records:

- run and configuration identity;
- required and optional stage outcomes;
- stable item identifiers and dependency skips;
- published artifact paths, hashes, sizes, and provenance;
- declared output roots and refusal of artifacts outside those roots;
- provider/model metadata, prompt versions, usage, and cost;
- quality results and failure summaries.

Inspect history with:

```bash
uv run start-run-history --root data/written_curriculums/.runs --json
```

Retention is plan-first. The command never removes anything unless both
`--prune` and `--apply` are supplied, and it only considers manifest-bearing
run directories:

```bash
uv run start-run-history \
  --root data/written_curriculums/.runs \
  --keep 10 --older-than-days 30 --prune --json
uv run start-run-history \
  --root data/written_curriculums/.runs \
  --keep 10 --older-than-days 30 --prune --apply --json
```

Review the first command’s JSON before applying the second. Never prune a run
that is the only copy of evidence required for a publication or incident
review.

## Cost and failure review

Usage is normalized to prompt tokens, completion tokens, total tokens,
estimated cost, observed provider cost, and request count. Estimates are not
spend. A budget refusal is persisted as a failed preflight manifest, and an
observed over-budget run cancels downstream work and refuses publication.

A resume starts with the saved usage totals, including the original estimate
and any billed attempts that failed. Restoring a stage adds no charge. Each
new attempt contributes its own receipt once, even if it fails. A run that
already exceeds its observed-cost limit cannot spend more by resuming.
If an older run appears inflated, reconcile it with the original receipts
before making a budget decision. Stage snapshots alone cannot identify
charges for superseded attempts.

For machine-readable operational output:

```bash
START_LOG_FORMAT=json uv run start-curriculum \
  --non-interactive --offline --dry-run --run-id ops-check --json
```

Logs redact common API-key and bearer-token forms. Prompts and provider error
body text are not used as exception messages.

## Artifact review

Use a stable checkout to examine publication findings alongside the artifact
inventory. Save any redirected output outside the data directories.

```bash
uv run start-review-artifacts
uv run start-review-artifacts --json | jq '.summary'
uv run start-review-artifacts --json | jq '.artifacts[] | select(.publication == "invalid")'
```

With an installed wheel, pass `--root` and the checkout to examine. The
review reads language settings from its `data/config` directory. The
`configuration` field records hashes of present YAML and Markdown language
files. An empty mapping means neither file was found. Both the declared script and
the characters in the translation use the same configuration. Missing or
malformed language settings produce a warning on translated Markdown.

Each row in the version 1.0 `artifact_review` report identifies one relative
path and SHA-256. The `summary.by_review` counts partition the inventory.
Read the first applicable category in this order.

| Category | What to check |
| --- | --- |
| `invalid` | Read the publication errors and check the actual source revision. |
| `unassessed` | The inventory covers a path outside publication validation, such as `data/entity_research`. Establish how to validate the output. |
| `warning` | Read the diagnostics even when the structural checks pass. |
| `duplicate` | Compare the purposes of files with the same digest before making a decision. |
| `missing_provenance` | Recover the producer and its inputs from authentic records or review retention. |
| `other` | Review the scientific content and evidence independently. |

A row can be invalid, lack provenance and duplicate another file at the same
time. The row keeps its `errors`, `warnings`, `has_provenance` and
`duplicate_group` regardless of its category. A repeated digest identifies
duplicate content. The provenance flag records markers recognized by the audit.
Reviewers must still verify their origin and relevance. The separate counts
for missing provenance, warnings and duplicate groups can overlap.

For Markdown, the audit reads nonempty `evidence_status`, `provider` or
`provenance` fields in the opening header. It ignores the filename and lesson
body. Repeated fields and unclosed headers cannot establish those values.
Check the companion JSON for the inputs and request records behind a marker.
New domain and curriculum records bind their Markdown files by name and
SHA-256 in `metadata.markdown_sha256`. Both validation modes check those
claims. Keep the declared files together when reviewing a bundle. Historical
outputs without those records still need their original evidence or regeneration.

For a visualization bundle, the audit grants manifest-based provenance
only after both nonempty lists of declared files pass. It checks SHA-256,
any recorded byte counts, unique relative paths and symlink boundaries.
The audit and publication validator read inputs under
`data/written_curriculums` in the checkout being reviewed. They ignore the
producer's historical `input_root` location. The generation stage supplies
its own configured curriculum directory. A stale source or chart invalidates
the bundle. Inspect the changed bytes and the producer before regenerating
anything. A matching digest establishes file identity only.

The command writes only to standard output and standard error. A successful
exit means the report was generated. Empty or inconsistent inventories, audit
errors and detectable changes between the two inventory passes stop the
review. These checks do not lock files. Recheck hashes if the checkout moves.

Use an explicit reviewed list of paths, or an object containing exactly one
of `keep` or `retained`, for curation. An explicit empty list retains nothing.
Diagnostic reports cannot serve as that decision. The publication checks and
human review below still apply.

Before applying a plan, compare the reviewed paths and hashes to a fresh
inventory. The curation command rechecks the plan against both manifests,
verifies the retained files and candidates, and checks archive destinations
before moving or removing the first file. It checks each candidate again
immediately before the operation. Use an idle checkout and preserve a
recoverable copy. A concurrent change or filesystem failure during the
operation can still interrupt a batch after some files have moved.

## Release evidence sequence

Build private packages with `uv build --out-dir "$output_dir"`. The source
archive includes configuration and prompts. It excludes the generated output
directories and their inventory. This keeps historical filenames that some
archive readers reject out of the build. The wheel contains the Python tools.
Neither package is a substitute for the checkout under review. Run the
publication checks against the complete checkout. Both strict checks fail
on an empty scan. With an installed wheel, specify the checkout explicitly.

```bash
start-audit-artifacts --root "$checkout" --check --fail-on-unprovenanced
start-validate-outputs --root "$checkout" --check --publication
```

Run the following in order and preserve the outputs for review:

```bash
uv run start-gate types
uv run start-gate audit
uv run start-gate artifacts
uv run start-gate docs
uv run start-gate numbers
uv run pytest --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=90 -q
```

The manual release workflow runs the types, audit and artifacts arms, both
strict publication checks and the 90% branch-aware coverage command. The
[docs and numbers arms](gate.md) are separate checks. Record the checkout
commit, package version and outcomes together. A passing ordinary `full`
arm alone does not demonstrate the release coverage floor.

Run `uv run start-validate-outputs --json --publication` to inspect individual
findings. Translation checks apply only to Markdown under
`data/translated_curriculums/`. A checkout or audience name containing that
phrase has no effect. A repeated diagnostic appears once in each applicable
list. Publication mode still promotes translation warnings to errors.

For a translation with `source_sha256` in its opening metadata, the validator
compares headings against the matching curriculum for that audience. The
generator hashes UTF-8 text after normalizing line endings. A malformed,
ambiguous or unmatched hash makes the translation invalid in both modes.
Restore the corresponding source or regenerate and review the translation.
Changing a hash to match a newer file would break the provenance record.

For historical translations without that field, heading comparison uses the
lexicographically last readable matching file, when available. Verify that
revision by hand before treating a difference as a translation defect.
A matching hash establishes which text was used for comparison. Translation
quality and publication approval still require human review.

The public-release gate additionally requires publication-mode content
validation, a complete provenance review, security sign-off, and human review
of any authorized live pilot. No local green check substitutes for those
human or external decisions.
