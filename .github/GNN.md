# GNN conformance

The `gnn-conformance` job (display name `gnn conformance (pinned)`) is
defined in [`.github/workflows/ci.yml`](workflows/ci.yml) and reads
`.github/gnn-pin.json`, which pins
`ActiveInferenceInstitute/Generalized_Notation_Notation` at `v5.3.0`
(`8db7dab691a9707854f7aa9622b3e2c269383332`).

The job verifies the pin and installed parser, then parses and type-checks the
pinned upstream `input/gnn_files/basics/static_perception.md` exemplar. It does
not scan repository `*.gnn.md` files; Start has none at this head. This is a
pipeline and pin conformance baseline, not a model claim.
