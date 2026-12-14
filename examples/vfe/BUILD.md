# Building the VFE demonstration

Use the Node version in [.nvmrc](.nvmrc) and the [committed lock](package-lock.json).
From this directory, build the browser bundle without requiring native capture
tools.

```sh
node --test model.test.js
npm ci --ignore-scripts
npm run build
git diff -- vfe-compiled.html
```

The [entry point](vfe-entry.jsx) imports the view and model. The
[builder](build-vfe.js) embeds React, ReactDOM, Lucide icons and the
application in [vfe-compiled.html](vfe-compiled.html). Full styling uses
the Tailwind CDN. No local server is needed.

Repeat the build to confirm identical bytes. Commit a changed page with
its corresponding source or dependency change. From the repository root
run `uv run start-gate docs` to check the embedded Lucide version and
the Canvas lock structure.

For GIFs, use the [capture checks](../AGENTS.md#capture-checks) and a clean
install with lifecycle scripts enabled. Canvas is needed by the encoder
only. The published page contains no native modules.
