# Repository-Level Technical Reference

## Overview

Start from the repository root with `uv sync --locked --all-extras --dev`.
Use the [gate guide](docs/development/gate.md) to select checks by change.

| Change | Local check | Evidence to inspect |
| --- | --- | --- |
| Guides, links or navigation | `uv run start-gate docs` | Strict site build and tracked-file validation |
| Pipeline or output schema | `uv run start-gate artifacts` | Fixture replay, output contracts and provenance baseline |
| Charts or diagrams | `uv run pytest tests/test_visualization_runner.py` | [Visualization manifest](data/visualizations/AGENTS.md) and hashes |

Run the [offline example](README.md#offline-example) in a fresh directory
before updating shared fixtures. Inspect the failed stage's checkpoint and
input hashes before changing a baseline. Keep provider calls out of offline checks.

The canonical forward backlog is [TODO.md](TODO.md). It contains only
unchecked future work; completed implementation checklists do not belong in
this reference.

## Entry Point Scripts

### `run.sh`
**Purpose**: Main interactive terminal UI for the START project

**Functions**:
- `main()`: Main execution flow with menu loop
- `show_main_menu()`: Displays main menu with options
- `system_health_check()`: Runs comprehensive system diagnostics
- `environment_setup()`: Sets up development environment
- `run_curriculum_generator()`: Launches interactive curriculum generator
- `repo_management()`: Manages repository cloning operations
- `dramatic_exit()`: Handles graceful exit with animations
- `boot_sequence()`: Displays boot animation sequence
- `check_dependencies()`: Validates required system commands
- `ensure_project_root()`: Ensures script runs from project root

**Dependencies**: Python 3, git, curl, uv package manager

### `run_docs.sh`
**Purpose**: Build, serve, and deploy documentation website

**Functions**:
- `open_browser(url)`: Opens URL in default browser
- `is_port_in_use(port)`: Checks if TCP port is in use
- `find_free_port(start_port)`: Finds next available port
- `select_runner()`: Selects the locked `uv run mkdocs` environment

**Modes**:
- `--serve`: Serve documentation with live reload
- `--build`: Build static site
- `--deploy`: Deploy to GitHub Pages

**Environment Variables**:
- `DOCS_ADDRESS`: Server address (default: 127.0.0.1)
- `DOCS_PORT`: Server port (default: 8000)
- `NO_OPEN`: Disable auto-opening browser
- `CI`: Disable auto-open in CI environments

## Configuration Files

### `pyproject.toml`
Project configuration including dependencies, build settings, and metadata.

### `pytest.ini`
Pytest configuration for test discovery and execution.

### `mkdocs.yml`
MkDocs configuration for documentation site structure and theming.

### `uv.lock`
Lock file for dependency versions managed by uv.

### Stable commands

- `uv run start-curriculum`: canonical acquire → prepare → process → parse → render orchestrator
- `uv run start-curriculum-gui`: loopback-only GUI by default
- `uv run start-clone`: clone external repositories via the CLI utility
- `uv run start-gnn`: run the cloned GNN pipeline (default steps 3,5,11,12) and summarize its outputs
- `uv run start-gate <arm>`: the gate entry point; arms are `lint`, `types`,
  `fast`, `full`, `docs`, `numbers`, `gnn`, `gnn-exemplar`, `artifacts`,
  `smoke`, `audit`, `lock`, `smoke-macos` (see `docs/development/gate.md`)
- `uv run start-validate-outputs --check`: structural output validation
- `uv run start-audit-artifacts --check --baseline data/artifact-manifests/current.json`:
  CI ratchet; fails on unprovenanced artifacts not recorded in the baseline
- `uv run start-audit-artifacts --check --fail-on-unprovenanced`:
  release gate; fails on any unprovenanced artifact
- `uv run start-review-artifacts --json` joins publication findings and inventory
  hashes for [read-only review](docs/development/operations.md#artifact-review).
  Keep the report outside generated data. Obtain a separate explicit keep list
  for any curation and run the strict publication checks independently.
- `uv run start-curate-artifacts`: plan-first curation with a reviewed allow-list
- `uv run start-regenerate-offline`: deterministic synthetic fixture generation
- `uv run start-run-history`: filesystem run-history inspection and pruning

## Tests

Run the suite from the repository root with the locked environment:

```bash
uv run pytest -q                      # full suite (pytest.ini sets testpaths = tests)
uv run pytest -m "not integration"    # skip integration-marked tests
uv run pytest tests/test_domain.py    # one file
```

Repository gates used by CI and the release workflow:

```bash
uv run python scripts/validate_repository.py
uv run mkdocs build --strict
```

The example visualizations under `examples/` are separate Node surfaces; each has its
own `package.json` with `build` and `capture-gifs` scripts (see `examples/*/README.md`).

## Main Directories

- `src/`: Core system implementation modules
- `learning/`: Curriculum creation scripts and workflows
- `data/`: Generated content and configuration files
- `docs/`: Documentation files
- `tests/`: Test suite
- `examples/`: Example files and demonstrations

## Cross-References

- [README.md](README.md) - User-facing project overview
- [docs/README.md](docs/README.md) - Documentation hub
- [learning/curriculum_creation/README.md](learning/curriculum_creation/README.md) - Curriculum creation guide
- [src/AGENTS.md](src/AGENTS.md) - Source code technical reference
