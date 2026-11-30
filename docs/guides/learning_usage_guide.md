## Learning Usage Guide

Use the curriculum creation usage guide to run end-to-end workflows.

- [Curriculum Creation Usage Guide](https://github.com/ActiveInferenceInstitute/Start/blob/486e638b47257e78d0516355cb17bb61fc3772dd/learning/curriculum_creation/USAGE_GUIDE.md)

### Learn from a pinned GNN exemplar locally

This exercise runs the static perception model from the registered GNN release.
It uses local files and the GNN parser and type checker. It does not call a
curriculum provider, so it needs no provider credentials.

Prepare an ordinary Git clone of
[GNN v5.4.0](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/tree/e2bba8ae2bb5c656558a59cfa5927229f3f4e436)
and run `uv sync --frozen --python 3.14` there. From the Start repository root,
set `START_GNN_CHECKOUT` to that checkout's absolute path:

```bash
START_GNN_CHECKOUT=/absolute/path/to/GeneralizedNotationNotation
study_dir=$(mktemp -d)
mkdir "$study_dir/models"
cp "$START_GNN_CHECKOUT/input/gnn_files/basics/static_perception.md" "$study_dir/models/"
uv run --locked start-gnn --require-pin --checkout "$START_GNN_CHECKOUT" \
  --python-executable "$START_GNN_CHECKOUT/.venv/bin/python" \
  --steps 3,5 --target "$study_dir/models" --output-dir "$study_dir/results" --json
```

Open the copied model and identify its prior and likelihood. Compare those
declarations with the Step 3 result in `$study_dir/results/3_gnn_output/` and
check the Step 5 verdict. `start_gnn_summary.json` records the checkout
identity and the completed steps. A pin mismatch stops the run before it
processes the model. [GNN checkout and run details](clones.md#running-the-gnn-pipeline)

The generated curriculum workflow and its
[education-contract source requirements](https://github.com/ActiveInferenceInstitute/Start/blob/486e638b47257e78d0516355cb17bb61fc3772dd/learning/curriculum_creation/README.md#education-contract-migration--blocked)
are separate from this local example.

To preview the guides locally, run `./run_docs.sh --serve`.


