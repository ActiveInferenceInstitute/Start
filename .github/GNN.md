# GNN conformance

The `gnn-conformance` job (display name `gnn conformance (pinned)`) is
defined in [`.github/workflows/ci.yml`](workflows/ci.yml) and reads
`.github/gnn-pin.json`, which pins
`ActiveInferenceInstitute/Generalized_Notation_Notation` at `v6.0.0`
(`574a43ed25670d52e1e6c0a8418ab25cb2f47041`).

The job verifies the pin and installed parser, then parses and type-checks the
pinned upstream `input/gnn_files/basics/static_perception.md` exemplar. It does
not scan repository `*.gnn.md` files; Start has none at this head. This is a
pipeline and pin conformance baseline, not a model claim.
