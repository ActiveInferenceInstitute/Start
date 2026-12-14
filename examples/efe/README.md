# Expected Free Energy: Gridworld Action Selection

Interactive visualization of the Expected Free Energy (EFE) mathematical framework for action selection in a gridworld environment.

## Overview

This directory contains a complete React-based interactive simulation demonstrating:
- Gridworld environment with Temperature and pH attributes per tile
- Agent with probabilistic beliefs about tile values
- Action evaluation using Expected Free Energy
- Expected negative log preference in bits
- Epistemic Value: expected information gain
- Interactive parameter adjustment with real-time visualization updates
- Multiple visualization types (gridworld, distributions, heatmaps, action evaluations)

Run `node --test model.test.js` in this directory to exercise the same
[model](model.js) used by the dashboard. The tests require no npm packages.

## Files

### `efe.jsx`
React/JSX component file with the complete EFE simulation. Uses React hooks, Tailwind CSS, and Lucide React icons.

### `efe-compiled.html`
Standalone HTML file compiled from `efe.jsx`. React and the model are bundled. Full styling requires access to the Tailwind CDN.

### `efe-entry.jsx`
Entry point for the build process. Imports the main component and makes React/ReactDOM globally available.

### `build-efe.js`
Build script that uses esbuild to compile the JSX component into a standalone HTML file.

## Building

See [BUILD.md](BUILD.md) for detailed build instructions.

Quick start:
```bash
cd examples/efe
npm ci
npm run build
```

## Usage

### Compiled Version
Simply open `efe-compiled.html` in any modern web browser.

### Development Version
The component can be used in a React project by importing `efe.jsx`.

## GIF Generation

Run the [capture checks](../AGENTS.md#capture-checks) in this directory.
They check actual frame encoding and independently compare the displayed
energy with the calculation expected after moving a slider.

```sh
npm ci
npm run build
npm run test:capture
npx playwright install chromium
npm run test:browser
npm run capture-gifs
```

To capture only the walkthrough, run `npm run capture-gifs -- full-demo`.

The complete run writes the following files under `gifs/`.
- `preference-sliders.gif` - Demonstrates preference distribution adjustments
- `action-execution.gif` - Shows action sampling and agent movement
- `tile-selection.gif` - Demonstrates tile clicking and belief inspection
- `action-prior.gif` - Shows action prior adjustments
- `posterior-demo.gif` - Demonstrates beta parameter and posterior visualization
- `sections-demo.gif` - Shows expanding/collapsing sections
- `full-demo.gif` - Complete interactive demonstration

The script uses Playwright to automate browser interactions, capture screenshots, and convert them to animated GIFs.

## Why the one-step score equals outcome risk here

Let `q(o|a)` predict the temperature and pH of the destination tile and
let `C(o)` be the normalized preference over those outcomes. Predictions
and preferences each factor over the two attributes. Logarithms use base
two. The board reveals both attributes exactly on arrival.

```text
cost(a) = −Σₒ q(o|a) log₂ C(o)
gain(a) = I(S;O | a) = H(O | a) − H(O | S,a)
G(a)    = cost(a) − gain(a)
        = KL(q(O|a) || C) + H(O | S,a)
```

Perfect observation sets the last conditional entropy to zero. In a noisy
model, retain this ambiguity term and average it over the predicted states.
The earlier score subtracted gain from outcome KL, counting the benefit of
uncertainty twice. This can reverse the ranking. With preferences (0.85, 0.15)
the certain prediction (1, 0) costs 0.234 bits in outcome KL, compared with
0.486 bits for (0.5, 0.5). The earlier score gave the latter −0.514 bits.

The grid starts with 12 equiprobable outcomes. For flat preferences both
cost and gain are log₂(12), giving zero EFE. Once observed, the same tile
offers zero gain. The minimum shown on the board uses G alone. Sampling uses
weights proportional to `prior(a) exp(−β G(a))`, with β in inverse bits.
At β = 0 the posterior is the normalized prior over actions with finite
cost. With no supported action, the board hides sampling until the user
restores positive weight. Manual action buttons still allow exploration.

## Navigation

- [AGENTS.md](AGENTS.md) - Technical reference for EFE files
- [BUILD.md](BUILD.md) - Build instructions
- [../README.md](../README.md) - Examples overview
- [../../README.md](../../README.md) - Main project README
