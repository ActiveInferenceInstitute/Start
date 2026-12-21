# Data & Outputs

This page summarizes where the system writes artifacts and what each directory contains.

## Research Artifacts

```text
data/
├── audience_research/       # Personalized learner/entity profiles (JSON/MD)
├── domain_research/         # Professional domain analyses (JSON/MD)
```

### Audience Research
- Inputs: entities defined in `data/config/entities.yaml`
- Outputs: `<display-name>_research_<YYYYMMDD>.json` (e.g. `Barry Bonds_research_20250903.json`); stable identifiers are recorded in metadata and manifests

### Domain Research
- Inputs: domains defined in `data/config/domains.yaml`
- Outputs: `<display-name>_research_<YYYYMMDD>.{json,md}` (e.g. `Coffee Roasting_research_20250903_073951.json`); stable identifiers are recorded in metadata and manifests

The Markdown header records the models used for analysis and curriculum
generation, the two prompt hashes, and the domain and foundation hashes.
The JSON records the digest of the Markdown document. Research and curriculum
generation hash the original file bytes before preparing requests and stop
before writing if a file changes during the run.

## Curriculum Content

```text
data/
├── written_curriculums/     # Generated curricula (per domain/entity)
├── translated_curriculums/  # Multilingual versions by language
```

### Written Curriculums

New bundles use a stable identifier for the folder, a complete Markdown
document, its JSON record and any requested section files. Earlier folders
can use the display name, as in `data/written_curriculums/Coffee Roasting/`.

For generated sections, compare each Markdown header with the named entry in
`metadata.generations` in the complete curriculum JSON. That entry identifies
the model, prompt, input digests and section content. Saving a standalone
section without a generation record adds no provenance claim. Reuse of a
new bundle requires matching research and foundation hashes and intact
Markdown files for that revision.

#### Reading the Coffee Roasting curriculum

In section 2 of the September 3, 2025 edition, follow the
[Computational Psychiatry Course](https://www.tnu.ethz.ch/en/teaching/cpcourse)
at the Translational Neuromodeling Unit and the
[pymdp repository](https://github.com/infer-actively/pymdp).
The original course path has also moved. Fixing the punctuation alone would leave a broken link.
The [reader guide](https://github.com/ActiveInferenceInstitute/Start/tree/main/data/written_curriculums/Coffee%20Roasting)
identifies the affected copies. These corrections concern navigation only.
The dated outputs retain their recorded bytes and original provenance status.

New section and complete curriculum writes check Markdown link destinations before any
output is saved. A period in place of the colon before the two slashes of an HTTP or
HTTPS address stops the write. Verify the actual destination before retrying. The check
runs offline and leaves literal code examples alone.

### Translated Curriculums
- Structure: stable language-ID subfolders (e.g., `spanish/`, `french/`, `chinese/`).
- Contents: `<entity-id>_curriculum_<language-id>_<timestamp>.md` with source hashes and parity metadata.

The header lists the models used across chunks, including any fallback.
The run record preserves structural checks and warnings. A translation with
warnings is marked `review_required`. A structural pass still requires
qualified language review before publication. If the source text changes
during translation the writer stops. Resume checks the complete header for
conflicting source hashes. Older translations with no hash or a single blank
field can still be reused when no version has a recorded hash. That legacy
policy provides no evidence of the source revision.

## Visualizations

```text
data/visualizations/
├── charts/curriculum_metrics.png
├── diagrams/                   # Stable-ID Mermaid flow diagrams
├── metrics/curriculum_metrics.{csv,json}
└── visualization_manifest.json # Input/output hashes and evidence boundary
```

### Generating Visualizations
Run from the repository root:

```bash
uv run start-curriculum --non-interactive --stages visualizations --json
```

The render stage returns only artifacts created by that invocation and does
not treat unrelated pre-existing files in the output directory as part of the new
bundle. Validate the resulting manifest with `start-validate-outputs`.

## Prompt Templates

```text
data/prompts/
├── research_domain_analysis.md
├── research_domain_curriculum.md
├── research_entity.md
└── translation.md
```

These drive LLM prompt engineering for research, curriculum, personalization, and translation.

## Configuration Files

```text
data/config/
├── entities.yaml
├── domains.yaml
└── languages.yaml
```

Use these to control which entities/domains/languages are processed.

## Auditing and curation

Audit is read-only. Curation requires a human-reviewed JSON allow-list and is
plan-first; mutation requires an explicit archive destination or `--remove`.

`--check` fails on unreadable or unsafe artifacts and on unprovenanced
artifacts not recorded in `--baseline`. CI passes
`--baseline data/artifact-manifests/current.json`, so the recorded debt stays
visible without failing every pull request; a new unprovenanced artifact still
fails. The release gate uses `--fail-on-unprovenanced`, which fails on any
unprovenanced artifact.

```bash
uv run start-audit-artifacts --root . --write data/artifact-manifests/current.json
uv run start-curate-artifacts --manifest data/artifact-manifests/current.json \
  --keep /path/to/reviewed-keep.json --only-duplicates --json
uv run start-curate-artifacts --manifest data/artifact-manifests/current.json \
  --keep /path/to/reviewed-keep.json --archive-dir /path/to/archive --apply --json
```
