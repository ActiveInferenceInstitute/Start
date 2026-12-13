# START: A Reviewable Filesystem Pipeline for Evidence-Labeled Learning Artifacts

**[Daniel Ari Friedman](https://orcid.org/0000-0001-6232-9096)** · Active Inference Institute

This manuscript carries forward the original engineering note and records how its evidence claims can be replayed.



The numbered Markdown sections assemble in filename order. `config.yaml` defines
publication metadata and PDF output. `preamble.md` supplies LaTeX configuration,
and `references.bib` supplies machine-readable citations.

## Render and verify

Run from the root of a clean Start checkout. The pinned Template renderer
requires Python 3.14 or newer. Install Git, uv, Pandoc, XeLaTeX, BibTeX, and the [Template LaTeX dependencies](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/guides/startup-and-setup.md):

```bash
source_checkout="$(pwd -P)"
slug="$(basename "$source_checkout")"
renderer_checkout="$(mktemp -d)/template"
git init -q "$renderer_checkout"
git -C "$renderer_checkout" remote add origin https://github.com/docxology/template.git
git -C "$renderer_checkout" fetch --depth=1 --filter=blob:none origin 87704feae0a4490ef7dad9c931d268e8c30273c2
git -C "$renderer_checkout" sparse-checkout set docs infrastructure scripts
git -C "$renderer_checkout" checkout --detach FETCH_HEAD
cd "$renderer_checkout"
uv sync --locked --no-dev
mkdir -p projects/working
ln -s "$source_checkout" "projects/working/$slug"
uv run --no-sync python scripts/pipeline/stage_03_render.py --project "working/$slug"
uv run --no-sync python scripts/pipeline/stage_04_validate.py --project "working/$slug"
```

Read the assembled PDF at `output/pdf/${slug}_combined.pdf` in the source checkout.
Its validation report and source-bound provenance receipt are in `output/reports/`.
The build writes generated artifacts under `output/`. Use a disposable source
checkout if the project is already using that directory for other output.

## Cover and graphical abstract

Acquire, prepare, process, parse and render produce files described by an artifact record in the run manifest. The [cover drawing](art/cover.svg) appears on physical page 1.

One hypothetical item links a file to a particular run. See the [graphical abstract](art/graphical-abstract.svg) on page 2.

The editable SVG drawings contain titles and text descriptions. The renderer
reads their checked-in PNG exports. After editing a drawing, reproduce both
exports from the repository root using librsvg and Arial.

```sh
for figure in cover graphical-abstract; do
  rsvg-convert -z 2 -o "docs/manuscript/art/$figure.png" "docs/manuscript/art/$figure.svg"
done
```
