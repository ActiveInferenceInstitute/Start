# External Repositories & Clone Management

The START project can optionally clone several Active Inference and
computational neuroscience repositories into `src/_clones/` for local
inspection and curriculum development. Cloned content is reference material
only: it is not automatically treated as verified evidence, imported into
generated curricula, or included in the release bundle.

## Repository Ecosystem

### Core Knowledge Resources

#### **cognitive** (Active Inference Institute Knowledge Graph)

- **URL**: [github.com/ActiveInferenceInstitute/cognitive](https://github.com/ActiveInferenceInstitute/cognitive)
- **Destination**: `src/_clones/cognitive`
- **Purpose**: Knowledge graph backing for curriculum development, providing structured Active Inference concepts and relationships
- **Integration**: Optional reference material; any use in a published artifact must be cited and reviewed

#### **gnn** (Generalized Notation Notation)

- **URL**: [github.com/ActiveInferenceInstitute/Generalized_Notation_Notation](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/)
- **Destination**: `src/_clones/gnn`
- **Revision**: `574a43ed25670d52e1e6c0a8418ab25cb2f47041` (v6.0.0) — the registered revision recorded in `src/repos/cloning.py`
- **Purpose**: Generalized Notation Notation (GNN) project by the Active Inference Institute
- **Integration**: Optional reference material; generated claims require independent source review. `start-gnn` runs the pipeline in this checkout and reports the artifacts it produced.

#### **cerebrum** (CEREBRUM)

- **URL**: [github.com/ActiveInferenceInstitute/CEREBRUM](https://github.com/ActiveInferenceInstitute/CEREBRUM)
- **Destination**: `src/_clones/cerebrum`
- **Purpose**: CEREBRUM project by the Active Inference Institute
- **Integration**: Optional reference material; generated claims require independent source review

#### **rxinfer** (RxInfer.jl Examples)

- **URL**: [github.com/ActiveInferenceInstitute/ActiveInferenceImplementations/tree/main](https://github.com/ActiveInferenceInstitute/ActiveInferenceImplementations/tree/main)
- **Destination**: `src/_clones/rxinfer`
- **Branch**: `main`
- **Purpose**: Work through the RxInfer.jl notebooks on message passing in factor graphs
- **Integration**: Optional source of examples; copied material requires licensing and technical review

### Implementation Resources

#### **activeinference** (ActInf_RxInfer)

- **URL**: [github.com/ActiveInferenceInstitute/ActInf_RxInfer/tree/main](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer/tree/main)
- **Destination**: `src/_clones/activeinference`
- **Branch**: `main`
- **Purpose**: Run the Julia coin-flip example and compare the posterior with its GNN specification
- **Integration**: Optional technical reference; generated claims require independent source review

#### **pymdp** (Python Active Inference)

- **URL**: [github.com/ActiveInferenceInstitute/pymdp/tree/master](https://github.com/ActiveInferenceInstitute/pymdp/tree/master)
- **Destination**: `src/_clones/pymdp`
- **Branch**: `master`
- **Purpose**: Python implementation of Active Inference and Free Energy Principle
- **Integration**: Optional implementation reference; generated examples require execution and review

#### **lean_niche** (Lean Theorem Proving & Verification)

- **URL**: [github.com/docxology/lean_niche](https://github.com/docxology/lean_niche)
- **Destination**: `src/_clones/lean_niche`
- **Purpose**: Lean environment for formal methods, proofs, and verification
- **Integration**: Formal verification examples and references for rigorous curricula

#### **template** (Thin Orchestrator Research Template)

- **URL**: [github.com/docxology/template](https://github.com/docxology/template)
- **Destination**: `src/_clones/template`
- **Purpose**: Research manuscript utilities using thin orchestrator pattern
- **Integration**: Reference for TDD-first pipelines and PDF generation

#### **axiom** (VERSES AXIOM)

- **URL**: [github.com/VersesTech/axiom](https://github.com/VersesTech/axiom)
- **Destination**: `src/_clones/axiom`
- **Purpose**: Knowledge operating system components and interfaces
- **Integration**: Reference architecture and potential data integration

## Clone Management

Steps

- Select repository (knowledge, implementation, examples)
- If not present, run clone utility
- If present, verify the remote and branch before a fast-forward update
- Verify destination and integration
- Use in pipeline (concept validation, examples, exercises)

Links

- Clone utility: `uv run start-clone` (the module is also importable as a Python API)
- GNN pipeline runner: `uv run start-gnn` (see [Running the GNN Pipeline](#running-the-gnn-pipeline))

### Interactive (recommended)

Use the Repository Manager from the main runner for a guided flow:

```bash
./run.sh
# Choose: "Repository Manager"
```

### Automated Cloning

Use the integrated clone utility for consistent repository management:

```bash
# Core knowledge graph
uv run start-clone --url https://github.com/ActiveInferenceInstitute/cognitive --dest src/_clones/cognitive --shallow

# Generalized Notation Notation (GNN)
uv run start-clone --url https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation --dest src/_clones/gnn --shallow

# CEREBRUM
uv run start-clone --url https://github.com/ActiveInferenceInstitute/CEREBRUM --dest src/_clones/cerebrum --shallow

# Bayesian inference examples (RxInfer.jl)
uv run start-clone --url https://github.com/ActiveInferenceInstitute/ActiveInferenceImplementations --dest src/_clones/rxinfer --branch main --shallow

# Julia model specifications and examples
uv run start-clone --url https://github.com/ActiveInferenceInstitute/ActInf_RxInfer --dest src/_clones/activeinference --branch main --shallow

# Python active inference
uv run start-clone --url https://github.com/ActiveInferenceInstitute/pymdp --dest src/_clones/pymdp --branch master --shallow

# Lean theorem proving (LeanNiche)
uv run start-clone --url https://github.com/docxology/lean_niche --dest src/_clones/lean_niche --shallow

# Research manuscript template (Thin Orchestrator)
uv run start-clone --url https://github.com/docxology/template --dest src/_clones/template --shallow

# VERSES AXIOM
uv run start-clone --url https://github.com/VersesTech/axiom --dest src/_clones/axiom --shallow
```

### Existing checkouts

The keys and destination directories are stable. The public sources for
`rxinfer`, `activeinference` and `pymdp` have changed. An existing local copy
keeps its original remote and branch. Check both before updating it. To
compare a different source, use a separate empty destination.

## Running the GNN Pipeline

The GNN checkout contains its own 25-step pipeline. `start-gnn` runs a bounded
selection (default steps 3, 5, 11, 12: parse, type-check, render, execute) and
reports what it produced: per-step statuses, artifact counts, artifact hashes,
and the models the pipeline recorded as consumed.

```bash
# Default: steps 3,5,11,12 over input/gnn_files/basics
uv run start-gnn

# Full exemplar corpus, with a machine-readable report
uv run start-gnn --target input/gnn_files --json

# Print the command without executing it
uv run start-gnn --dry-run

# Clone the registered repository first when the checkout is missing
uv run start-gnn --clone

# Fail closed when the checkout is not the registered revision
uv run start-gnn --require-pin
```

Behaviour

- The interpreter is the checkout's own `.venv` when present, then
  `uv run --frozen --no-sync python` (no environment mutation), then the
  interpreter running START. Override with `--python-executable`.
- The default output directory is the upstream default `<checkout>/output`;
  `--output-dir <path>` keeps a run outside the checkout.
- Each run writes `start_gnn_summary.json`, `start_gnn_stdout.log` and (when
  non-empty) `start_gnn_stderr.log` beside the pipeline artifacts.
- The report states the checkout HEAD and its relation to the registered
  revision (`at_revision`, `ahead_of_revision`, `diverged`, or `unknown` when a
  shallow clone cannot resolve the revision object).
- Exit codes: `0` pipeline ran, `1` pipeline failed, `2` run refused.

## Integration with Curriculum Pipeline

### Knowledge Graph Integration

- **cognitive** repository provides structured concept relationships
- Available for manual inspection when explicitly cloned
- Does not by itself make generated content authoritative or independently verified

### Code Example Integration

- **pymdp** and **ActInf_RxInfer** provide working code examples
- May inform hands-on sections when explicitly selected by a human
- Examples must be tested, attributed, and checked against their license requirements

### Educational Resource Enhancement

- Work through the **ActiveInferenceImplementations** notebooks in order.
- Compare the Beta-Bernoulli posterior in **ActInf_RxInfer** with the prior and observation count in `specs/coin_flip.gnn.md`.
- Use the **pymdp** examples to see how the Python package represents partially observable models.

## Repository Structure After Cloning

```text
src/_clones/
├── cognitive/                 # Knowledge graph and concept definitions
│   ├── content/              # Structured Active Inference content
│   └── ontologies/           # Formal concept relationships
├── gnn/                       # Generalized Notation Notation
├── cerebrum/                  # CEREBRUM
├── rxinfer/                   # Bayesian inference examples (RxInfer.jl)
│   ├── RxInfer.jl/           # Bayesian inference notebooks
│   └── scripts/              # Verification scripts
├── activeinference/           # Julia model examples
│   ├── docs/                 # Educational documentation
│   ├── examples/             # Code examples and tutorials
│   └── src/                  # Core implementation
├── pymdp/                     # Python Active Inference
│   ├── examples/             # Example scripts and demonstrations
│   └── pymdp/                # Core Python package
├── lean_niche/                # Lean theorem proving & verification environment
│   ├── src/                  # Lean and Python sources
│   ├── docs/                 # Project docs and verification workflows
│   └── examples/             # Example proofs and verification scripts
├── template/                  # Thin orchestrator research manuscript template
└── axiom/                     # VERSES AXIOM knowledge operating system
```

## Usage in Curriculum Development

### Content Enhancement

- Consult cloned repositories as candidate sources for Active Inference content
- Adapt examples only after checking provenance, license, version, and technical behavior
- Use graph structure as an organizing aid, not as independent validation

### Technical Integration

- Import code examples only through an explicit, reviewed workflow
- Generate domain-specific exercises only after executing or otherwise validating them
- Provide working implementations with source attribution and version metadata

### Quality Assurance

- Validate curriculum content against cited, independently reviewed sources
- Check technical accuracy using reference implementations without treating them as proof
- Maintain consistency with Active Inference Institute standards

## Verification & Maintenance

### Verify Clone Integrity

```bash
# Path exists and is a git repo
test -d src/_clones/cognitive/.git && echo OK

# Show remote and branch
git -C src/_clones/cognitive remote -v
git -C src/_clones/cognitive branch --show-current
```

### Update a verified clone

For the current public Python companion, confirm the remote is
`https://github.com/ActiveInferenceInstitute/pymdp` and the branch is
`master`. Stop if the checkout has local changes or either value differs.

```bash
git -C src/_clones/pymdp remote get-url origin
git -C src/_clones/pymdp branch --show-current
git -C src/_clones/pymdp status --short
git -C src/_clones/pymdp pull --ff-only origin master
```

### Other learning resources

To use an access-restricted teaching fork, supply its HTTPS URL, branch
and a separate destination explicitly with `uv run start-clone`. This
keeps your fork out of the default selection. Use your existing Git
credential helper and keep credentials out of the URL.
