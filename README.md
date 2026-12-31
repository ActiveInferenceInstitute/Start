# START: Scalable, Tailored Active-inference Research & Training

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

> **An advanced AI-powered system for creating personalized Active Inference and Free Energy Principle curricula**
> Quick links: [activeinference.institute](https://www.activeinference.institute/) • [activities.activeinference.institute](https://activities.activeinference.institute/) • [x.com/InferenceActive](https://x.com/InferenceActive) • [discord.activeinference.institute](https://discord.activeinference.institute/) • [donate.activeinference.institute](http://donate.activeinference.institute/) • [youtube.com/c/ActiveInference](https://www.youtube.com/c/ActiveInference/) • [video.activeinference.institute](https://video.activeinference.institute/)

Choose a subject, a learner and a language. START takes a curriculum through
research, preparation, generation, parsing and rendering. To explore an authored
lesson, start with the [Gaussian perception lab](docs/guides/gaussian_perception_lab.md).
To try the pipeline without provider accounts, run the [offline example](#offline-example).

> 📌 Start here: **[here.md](here.md)** — interactive landing for the full experience. Also see the **[Docs Hub](docs/README.md)** and this **README** for GitHub-oriented navigation.

## Contents

- [Documentation (Live)](#-documentation-live)
- [Quick Links](#-quick-links)
- [Status](#status)
- [Key Features](#-key-features)
- [Quick Installation](#%EF%B8%8F-quick-installation)
- [Getting Started](#-getting-started)
- [Configuration System](#%EF%B8%8F-configuration-system)
- [Development & Testing](#-development--testing)
- [License & Citation](#-license--citation)
- [Contact & Support](#-contact--support)

## Status

- **Python distribution versions follow UTC release dates.** The Git tag uses
  `vYYYY.MM.DD`. Python metadata omits leading zeros. Additional releases on
  the same day append `.1`, `.2` and so on. For example, `v2027.01.04.1`
  corresponds to `2027.1.4.1`. The curriculum artifacts, GNN dependencies
  and Node examples retain their own versions and provenance.
- **Runs offline by default.** The test suite, repository validation, output
  validation, deterministic offline fixtures, and the docs build need no network
  or API keys.
- **Live research and generation need credentials.** The Perplexity and
  OpenRouter stages require `PERPLEXITY_API_KEY` and `OPENROUTER_API_KEY` (see
  [Environment](docs/reference/environment.md)); without them, use the offline fixture path
  (`uv run start-regenerate-offline`) and the local provider-protocol tests.
- **The example visualizations are separate Node surfaces.** `examples/vfe/` and
  `examples/efe/` need their own `npm install`; they are not part of the Python
  package or its test suite.
- **Outputs are generated and committed.** Directories under `data/` hold
  generated artifacts that carry provenance/evidence status; see
  [Data & Outputs](docs/architecture/data_outputs.md). Known repository defects and the
  forward backlog live in [TODO.md](TODO.md).

## Authored learning material

The [Gaussian perception lab](docs/guides/gaussian_perception_lab.md) uses the
bundled simulator. Its learning objectives and glossary are recorded in the
repository's [Education contract](education-contract.json).

## 🌐 Documentation (Live)

- GitHub Pages site: [activeinferenceinstitute.github.io/Start](https://activeinferenceinstitute.github.io/Start/)

## 🔗 Quick Links

- **Docs Hub**: [docs/README.md](docs/README.md)
- **Start Here (interactive)**: [here.md](here.md)
- **Getting Started**: [docs/guides/getting_started.md](docs/guides/getting_started.md)
- **Environment Setup**: [docs/reference/environment.md](docs/reference/environment.md)
- **Pipeline Overview**: [docs/architecture/pipeline.md](docs/architecture/pipeline.md)
- **Testing Guide**: [docs/development/TESTING.md](docs/development/TESTING.md)
- **Configuration Reference**: [docs/reference/configuration.md](docs/reference/configuration.md)
- **Examples & Outputs**: [docs/guides/examples.md](docs/guides/examples.md)
- **Clone Management**: [docs/guides/clones.md](docs/guides/clones.md)
- **Conventions**: [docs/development/conventions.md](docs/development/conventions.md)
- **User Usage Guide (GitHub)**: https://github.com/ActiveInferenceInstitute/Start/blob/main/learning/curriculum_creation/USAGE_GUIDE.md
- **API Integration (GitHub)**: https://github.com/ActiveInferenceInstitute/Start/blob/main/learning/curriculum_creation/README.md

## ▶️ Run the Experience

- **Matrix Terminal UI** (end-to-end interactive):

```bash
./run.sh
```

- **Documentation Website** (serve, build, deploy):

```bash
# Serve locally with live reload
./run_docs.sh --serve

# Build static site to ./site and open it
./run_docs.sh --build

# Deploy to GitHub Pages and open the URL
./run_docs.sh --deploy
```

## 📚 Documentation Overview

- High-level docs live under `docs/`. Each page is modular and links to deeper guides.
- Start with the **[Docs Hub](docs/README.md)**, then dive into:
  - **[Getting Started](docs/guides/getting_started.md)** — install, first research session, generate outputs
  - **[Environment](docs/reference/environment.md)** — prerequisites, API keys, CI parity
  - **[Pipeline](docs/architecture/pipeline.md)** — architecture, stages, data layout
  - **[Testing](docs/development/TESTING.md)** — policies, markers, offline/CI rules
  - **[Configuration](docs/reference/configuration.md)** — YAML schemas and CLI usage
  - **[Examples](docs/guides/examples.md)** — where to find generated artifacts

## 🚀 **Key Features**

```mermaid
graph LR
  A[START] --> R[Research]
  A --> C[Content Generation]
  A --> V[Visualizations]
  A --> T[Translation]
  A --> Q[Quality & Testing]
  R --> R1[Perplexity API]
  C --> C1[OpenRouter LLMs]
  V --> V1[Charts & Mermaid]
  T --> T1[Configured languages]
  Q --> Q1[pytest, ruff, black]

  click R "docs/architecture/pipeline.md" "Pipeline"
  click Q "docs/development/TESTING.md" "Testing"
  click V "docs/architecture/pipeline.md" "Visualizations"
  click T "docs/architecture/pipeline.md" "Translation"
```

### 🔍 **Intelligent Research**

- **Live Domain Analysis**: Optional research using Perplexity API for current industry insights
- **Personalized Learner Profiling**: In-depth analysis of individual learning needs and backgrounds  
- **Configurable Professional Domains**: Life sciences, technology, business, healthcare, education, and more
- **Configuration-Driven**: YAML-based target management with priority and category filtering
- **Enhanced Error Handling**: Robust validation and retry mechanisms for reliable operation

### ✍️ **Advanced Content Generation** 

- **Structured Curricula**: Prompt-guided learning programs whose actual scope is checked by output quality gates
- **Prompt-defined Modules**: structured learning units with integrated assessment prompts; generated scope is recorded and requires review
- **Prompt-Guided Analyses**: Research and personalization prompts with explicit length, structure, citation, and evidence checks
- **Enhanced Prompts**: Section frameworks with validation and quality assurance; generated length is not a factual guarantee
- **Content Quality Validation**: Automatic checking for completeness and consistency

### 📊 **Rich Visualizations**

- **Data Charts**: PNG visualizations of curriculum metrics and learning analytics
- **Process Diagrams**: Mermaid flowcharts showing curriculum structure and pathways
- **Interactive Elements**: Visual learning aids and conceptual frameworks
- **Metrics Dashboard**: Comprehensive curriculum analysis and reporting

### 🌍 **Multilingual Excellence**

- **Configured Languages**: Language and script mappings are loaded from `data/config/languages.yaml`
- **Cultural Adaptation**: Full localization beyond literal translation
- **Quality Boundaries**: Structural, parity, and script checks are automated; fluency and technical accuracy still require human review
- **Smart Language Handling**: Configured language/script mappings with explicit warnings for unsupported or unverified outputs

### 🧪 **Comprehensive Testing & Quality Assurance**

- **Test Suite**: Unit, integration, CLI, GUI, repository, and pipeline coverage; run `uv run pytest --collect-only -q` for the current count
- **Provider Validation**: Real local HTTP protocol tests by default; live provider probes are opt-in
- **Error Scenario Coverage**: Comprehensive testing of edge cases and error conditions
- **Continuous Integration**: every CI step is one `uv run start-gate <arm>`: lint, types, fast/full tests, docs and link validation, artifact contracts, dependency audit, and the pinned GNN conformance check
- **Reviewable methods**: First-principles constraints, falsifiable engineering hypotheses, and a manuscript-facing evidence note

## 📦 **Core Pipeline Scripts**

### Configuration-Based Research

See `docs/guides/getting_started.md` for full command lists and script paths.

### Learn More

- Docs Hub: `docs/README.md`
- Getting Started: `docs/guides/getting_started.md`
- Configuration: `docs/reference/configuration.md`
- Examples & Outputs: `docs/guides/examples.md`
- Pipeline & Architecture: `docs/architecture/pipeline.md`
- Environment & CI: `docs/reference/environment.md`
- Testing Policy: `docs/development/TESTING.md`
- Clone Management: `docs/guides/clones.md`

## 🛠️ **Quick Installation**

Use Python 3.11 or newer (the [project default](.python-version) is 3.12),
Git and [uv](https://astral.sh/uv). The first sync downloads dependencies.

```bash
git clone https://github.com/ActiveInferenceInstitute/Start.git
cd Start
uv sync --locked --all-extras --dev
```

### Offline example

From the repository root, run the five stages on a synthetic lesson in a
temporary directory. This keeps the committed fixtures intact.

```bash
demo=$(mktemp -d)
uv run --locked start-regenerate-offline --output-dir "$demo"
cat "$demo"/fixtures/*/rendered/curriculum.md
```

Look for `offline fixture run offline-fixture: ok`. Trace the lesson back to
its inputs in `$demo/.runs/offline-fixture/manifest.json`. The status
`offline_fixture` identifies synthetic material. Review factual claims separately.

## 🎯 **Getting Started**

For live research and generation, use the [provider setup guide](docs/reference/environment.md)
and [first-run instructions](docs/guides/getting_started.md). Keep credentials
in a local environment file. The offline example needs no keys.

## ⚙️ **Configuration System**

See the [configuration reference](docs/reference/configuration.md) for YAML
examples and CLI usage.

## 📈 **Generated Content Quality**

### Research Analysis (Enhanced with new prompts)
- **Domain Reports**: Prompt-targeted professional landscape analysis, validated for structure and provenance
- **Entity Profiles**: Prompt-targeted personalized learning strategies, validated before publication
- **Evidence-labeled Data**: Live, source-material, synthetic, and offline-fixture outputs remain distinguishable
- **Source-aware Generation**: Provider, model, prompt, input hashes, citations, and quality status are recorded when available

### Curriculum Content (Professional-grade)
- **Structured Programs**: Comprehensive learning experiences whose sections and quality status are recorded in manifests
- **Modular Design**: Prompt-defined frameworks with integrated assessments where the generated artifact passes validation
- **Practical Applications**: Real-world case studies and hands-on exercises
- **Professional Integration**: Career development and workplace applications

### Multilingual Adaptations (Cultural excellence)
- **Full Localization**: Examples adapted to target cultures
- **Technical Accuracy**: Precise translation of scientific terms
- **Educational Quality**: Maintains pedagogical effectiveness across languages
- **Review Required**: Translation completeness and script checks are automated; publication requires qualified language review

## 🏗️ **System Architecture**

```mermaid
flowchart TD
  A[data/config/*] --> B[Research]
  B --> C[Curriculum]
  C --> D[Visualizations]
  D --> E[Translations]
  E --> F[data/* outputs]

  click B "docs/architecture/pipeline.md" "Pipeline"
  click F "docs/README.md" "Docs Hub"
```

See `docs/architecture/pipeline.md` for architecture, templates, and data flow.

### Prompt Template System
```
data/prompts/
├── research_domain_analysis.md     # 6-section domain framework (3K-5K words)
├── research_domain_curriculum.md   # Prompt-defined curriculum generation framework
├── research_entity.md              # 6-section personalization (5K-8K words)
├── curriculum_section.md           # Prompt target for a substantial module (not a duration guarantee)
└── translation.md                  # 7-section multilingual framework
```

### Quality Assurance Framework
- **Comprehensive Testing**: pytest with TDD approach
- **Code Quality**: ruff linting and black formatting  
- **API Integration**: Real-time validation with Perplexity and OpenRouter
- **Content Standards**: Structural, provenance, and quality-gate validation with explicit human-review boundaries

## 📊 **Example Outputs**

See `docs/guides/examples.md` for example outputs and paths.

## 🎯 **Use Cases & Applications**

### Educational Institutions
- **University Courses**: Neuroscience, psychology, AI program curricula
- **Professional Development**: Corporate training for data science, healthcare, management
- **Research Training**: Graduate-level courses with theory and implementation

### Individual Learning  
- **Self-Directed Study**: Personalized curricula based on background and goals
- **Career Transition**: Bridge existing expertise to Active Inference applications
- **Academic Research**: Foundation for thesis work and research projects

### Organizational Training
- **Technology Companies**: AI ethics, decision frameworks, intelligent systems
- **Healthcare Organizations**: Evidence-based practice, clinical decision support
- **Consulting Firms**: Advanced analytical frameworks, problem-solving methodologies

## 📚 **Comprehensive Documentation**

### 🚀 **Getting Started Guides**
- See the Docs Hub for the complete documentation: `docs/README.md`
- Environment Setup: `docs/reference/environment.md`
- Pipeline Overview: `docs/architecture/pipeline.md`
- Methods & evidence protocol: `docs/architecture/methods.md`
- Manuscript-facing engineering note: `docs/manuscript/README.md`
- Usage Guide: `learning/curriculum_creation/USAGE_GUIDE.md`

### 🔧 **Technical References** 
- API Documentation: `learning/curriculum_creation/README.md`
- Configuration Reference & Docs Hub: `docs/README.md`
- Clone Management: `docs/guides/clones.md`

### 📋 **Advanced Topics**
- **Prompt Engineering**: Custom templates in `data/prompts/`
- **Extension Development**: Adding new domains and entities
- **Integration Patterns**: Incorporating START into existing workflows

## 🤝 **Active Inference Ecosystem Integration**

- **Website**: [activeinference.institute](https://www.activeinference.institute/)
- **Activities**: [activities.activeinference.institute](https://activities.activeinference.institute/)
- **X (Twitter)**: [x.com/InferenceActive](https://x.com/InferenceActive)
- **Discord**: [discord.activeinference.institute](https://discord.activeinference.institute/)
- **Donate**: [donate.activeinference.institute](http://donate.activeinference.institute/)
- **YouTube**: [youtube.com/c/ActiveInference](https://www.youtube.com/c/ActiveInference/)
- **Livestreams**: [video.activeinference.institute](https://video.activeinference.institute/)

See also: implementation repos and knowledge resources in [docs/guides/clones.md](docs/guides/clones.md).

## 🔄 **Development Roadmap**

The actionable forward backlog is maintained in [TODO.md](TODO.md), the sole
canonical list of future work.

## 🤝 **Contributing**

We welcome contributions! See our [Contributing Guide](docs/development/CONTRIBUTING.md) for details on:

- Code style and development process
- Pull request procedure and review guidelines
- Community guidelines and communication
- Testing requirements and quality standards

### Development Workflow
```bash
# Set up development environment
uv sync --locked --all-extras --dev

# Run quality checks through the one gate entry point (see docs/development/gate.md)
uv run start-gate          # default arm: fast selection
uv run start-gate lint     # ruff, black, shell syntax
uv run start-gate full     # full suite with the coverage floor

# Stable installed entry points
uv run start-curriculum --help
uv run start-clone --help
uv run start-validate-outputs --check
uv run start-review-artifacts
```

For [publication review](docs/development/operations.md#artifact-review), the
last command counts each artifact once. Use `--json` to retain the complete
set of overlapping findings, including missing provenance and duplicates.

## 🧪 **Development & Testing**

### Testing Framework
The project includes a comprehensive testing framework covering:
- **Unit Tests**: Individual component testing with local protocols and temporary data
- **Integration Tests**: End-to-end pipeline validation
- **Provider Tests**: Local HTTP completion servers exercising the production client protocol
- **Error Handling**: Edge cases and failure scenarios
- **Repository Gates**: Authored terminology, stale path, Markdown link, and tracked JSON/YAML/TOML validation

### Running Tests
```bash
# One entry point, one command per arm; CI calls the same arms
uv run start-gate          # default arm: fast selection
uv run start-gate full     # full suite, 80% branch-aware coverage floor
uv run start-gate docs     # mkdocs build --strict + link/config validation
uv run start-gate --list   # every arm with its exact argv

# Focused local runs
uv run pytest tests/test_domain.py     # Specific test file
uv run pytest -m integration           # Only integration-marked tests

# Measured arm runtimes, selection counts, and coverage
# docs/_generated/gate-timings.md (rewritten by `uv run start-gate measure`)
```

### Development Guidelines
- **Code Quality**: Black formatting, Ruff linting, comprehensive type hints
- **Testing**: Write tests for all new functionality using real local I/O
- **Documentation**: Include docstrings and update relevant docs
- **Error Handling**: Implement graceful degradation and user-friendly messages

### Project Structure
```
├── src/                    # Core system modules
│   ├── common/            # Shared utilities
│   ├── perplexity/        # API integrations  
│   ├── system/            # System utilities
│   └── terminal/          # CLI components
├── learning/              # Educational pipeline scripts
├── tests/                 # Test suite (run pytest --collect-only for the current count)
├── docs/                  # Documentation
│   ├── development/TESTING.md    # Testing guide
│   └── reference/environment.md  # Setup instructions
└── data/                  # Generated content storage
```

For detailed testing information, see `docs/development/TESTING.md`.

## 📄 **License & Citation**

This work is licensed under a [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/) - see the [LICENSE](LICENSE) file for details.

### DOI & Archive
[![DOI](https://zenodo.org/badge/903921695.svg)](https://doi.org/10.5281/zenodo.17047617)

This repository is archived and citable via Zenodo: **10.5281/zenodo.17047617**

### Citation
If you use START in academic work, please cite:
```
Daniel Ari Friedman, & Active Inference Institute. (2025). 
ActiveInferenceInstitute/Start: v1 (v1). Zenodo. 
https://doi.org/10.5281/zenodo.17047617

START: Scalable, Tailored Active-inference Research & Training
Active Inference Institute (2024)
https://github.com/ActiveInferenceInstitute/Start
Licensed under Creative Commons Attribution 4.0 International
```

[`CITATION.cff`](CITATION.cff) holds the machine-readable record.

## 🙏 **Acknowledgments**

- **Active Inference Institute** for foundational research and community support
- **Contributors** to pymdp, ActiveInference.jl, RxInfer.jl, and related implementation packages
- **Educational partners** providing feedback and validation for curriculum effectiveness
- **Open source community** for tools, libraries, and collaborative development

## 📬 **Contact & Support**

- **GitHub Issues**: [Project Issues](https://github.com/ActiveInferenceInstitute/Start/issues)
- **Community**: [Active Inference Institute](https://www.activeinference.institute/)
- **Email**: [blanket@activeinference.institute](mailto:blanket@activeinference.institute)

## 🌟 **Join the Community**

Together we're building tools to make Active Inference accessible and adaptable across domains, languages, and perspectives. **START** represents a new paradigm in AI-powered educational content creation - join us in making advanced neuroscience and cognitive science accessible to learners worldwide!

**[📚 Explore Documentation](docs/README.md) | [🚀 Get Started](#%EF%B8%8F-quick-installation) | [🤝 Join Community](https://www.activeinference.institute/)**

## Institute Shortlinks (email-friendly)

- 2025: [2025.activeinference.institute](https://2025.activeinference.institute/)
- Active Blockference: [active-blockference.activeinference.institute](https://active-blockference.activeinference.institute)
- Activities: [activities.activeinference.institute](https://activities.activeinference.institute)
- Affordances: [affordances.activeinference.institute](https://affordances.activeinference.institute/)
- BoD: [bod.activeinference.institute](https://bod.activeinference.institute)
- Discord: [discord.activeinference.institute](https://discord.activeinference.institute)
- Donate: [donate.activeinference.institute](http://donate.activeinference.institute)
- Ecosystem: [ecosystem.activeinference.institute](https://ecosystem.activeinference.institute)
- EduActive: [eduactive.activeinference.institute](https://eduactive.activeinference.institute)
- Fellows: [fellows.activeinference.institute](https://fellows.activeinference.institute)
- Fellowship: [fellowship.activeinference.institute](https://fellowship.activeinference.institute)
- Intern: [intern.activeinference.institute](https://intern.activeinference.institute)
- Knowledge Engineering: [knowledge-engineering.activeinference.institute](https://knowledge-engineering.activeinference.institute)
- Measure: [measure.activeinference.institute](https://measure.activeinference.institute)
- Mentorship: [mentorship.activeinference.institute](https://mentorship.activeinference.institute/)
- Newsletter: [newsletter.activeinference.institute](https://newsletter.activeinference.institute)
- Obsidian: [obsidian.activeinference.institute](https://obsidian.activeinference.institute)
- Ontology: [ontology.activeinference.institute](https://ontology.activeinference.institute)
- Partnership: [partnership.activeinference.institute](https://partnership.activeinference.institute)
- Partnerships: [partnerships.activeinference.institute](https://partnerships.activeinference.institute)
- PayPal: [paypal.activeinference.institute](https://paypal.activeinference.institute)
- Prepare: [prepare.activeinference.institute](https://prepare.activeinference.institute)
- Projects: [projects.activeinference.institute](https://projects.activeinference.institute)
- ReInference: [reinference.activeinference.institute](https://reinference.activeinference.institute)
- RxInfer: [rxinfer.activeinference.institute](https://rxinfer.activeinference.institute)
- SAB: [sab.activeinference.institute](https://sab.activeinference.institute)
- Strategy: [strategy.activeinference.institute](https://strategy.activeinference.institute)
- Support: [support.activeinference.institute](https://support.activeinference.institute)
- Symposium: [symposium.activeinference.institute](https://symposium.activeinference.institute/)
- Textbook Group: [textbook-group.activeinference.institute](https://textbook-group.activeinference.institute)
- TNB: [tnb.activeinference.institute](https://tnb.activeinference.institute/)
- Video: [video.activeinference.institute](https://video.activeinference.institute)
- Volunteer: [volunteer.activeinference.institute](https://volunteer.activeinference.institute)
- Wave Hypothesis: [wave-hypothesis.activeinference.institute](https://wave-hypothesis.activeinference.institute/)
- Weekly: [weekly.activeinference.institute](https://weekly.activeinference.institute/)
- Welcome: [welcome.activeinference.institute](https://welcome.activeinference.institute)

## Repository sidecar

The [repository sidecar](.aii/README.md) documents START's `aii-sidecar/v1`
metadata. The [tracked configuration](.aii/config.yaml) records the project's
category, maturity, ecosystem relations, key artifacts, provenance, and portable
tasks.

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
