# Checking the free energy demonstrations

Each directory owns its mathematical model, React view, build script, capture
scenarios and locked dependencies. Share the [capture utilities](capture.mjs)
across both dashboards. Keep the equations, observation models and units in
their own modules.

| Question | Module | Quantity |
| --- | --- | --- |
| Which action should an agent take? | [Gridworld model](efe/model.js) | Expected free energy in bits, with a perfectly observed outcome after acting |
| How well does a belief approximate a posterior? | [Gaussian model](vfe/model.js) | Variational free energy in nats, with the observation and model fixed during manual exploration |

Run the numerical checks from the repository root with Node alone.

```sh
node --test examples/efe/model.test.js examples/vfe/model.test.js
```

## Rebuilding a page

Follow the pinned Node version in each example's `.nvmrc`. The
[gridworld build](efe/BUILD.md) and [perception build](vfe/BUILD.md) use
separate lockfiles. React, ReactDOM and Lucide are bundled with esbuild.
The page still loads Tailwind CSS from its CDN. The lockfile and the
embedded Lucide license banner must agree. Check from the repository root
with `uv run start-gate docs`.

## Capture checks

Run these commands inside each example directory. Native image encoding needs
the Canvas binary. An install with lifecycle scripts disabled supports the
HTML build only. Use a normal clean install for capture.

```sh
npm ci
npm ls canvas gifencoder
npm run build
npm run test:capture
npx playwright install chromium
npm run test:browser
npm run capture-gifs -- full-demo
```

- The [encoder check](capture.test.mjs) exercises the native modules from
  the current directory, frame timing, a missing output directory and a failed
  frame. The writer stages the animation beside the destination, so a decoding
  error leaves a prior successful GIF intact.
- The [browser check](capture.browser.test.mjs) uses the same slider helper as
  production. A direct assignment to the element's value can leave the React
  calculation unchanged. Check the displayed quantity against an independent
  calculation and compare the screenshots.
- The npm override on gifencoder refers to the direct Canvas requirement via
  `$canvas`. Check the installed tree as well as the lock after an update.
  A previous nested copy can survive a lockfile refresh. If the encoder gains
  native support for the chosen Canvas range, reevaluate whether the override
  is still necessary.
- The capture commands use Playwright's full Chromium channel in headless mode.
  Omit scenario names to run all demonstrations. To review a targeted change,
  supply the scenario names listed in [EFE](efe/README.md#gif-generation) or
  [VFE](vfe/README.md#gif-generation) without the `.gif` suffix.
