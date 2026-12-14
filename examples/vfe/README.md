# Variational Free Energy: Perception Simulation

Interactive visualization of the Variational Free Energy (VFE) mathematical framework for perception.

## Overview

This directory contains a complete React-based interactive simulation demonstrating:
- Gaussian generative model (prior and likelihood)
- Recognition model (approximate posterior)
- Free Energy vs Surprise relationship
- Interactive parameter adjustment with real-time visualization updates
- Multiple visualization types (distributions, landscapes, trade-off plots)

Run `node --test model.test.js` in this directory to exercise the same
[model](model.js) used by the dashboard. The tests require no npm packages.

## What changes when you move the posterior mean

For fixed observation and Gaussian model, the negative log evidence is
constant. The dashboard uses natural logarithms and reports nats.

```text
F(q) = −log p(o) + KL(q(s) || p(s|o))
```

Open **Manual Exploration** and switch on **Override optimal belief**.
Moving the mean by one posterior standard deviation adds exactly 0.5
nat to F with the posterior variance held at its optimum. Compare the
unchanged surprise with the growing gap. The complexity term uses the
prior as its reference, while the gap uses the exact posterior.

## Files

### `vfe.jsx`
React/JSX component file with the complete VFE simulation. Uses React hooks, Tailwind CSS, and Lucide React icons.

### `vfe-compiled.html`
Standalone HTML file compiled from `vfe.jsx`. React and the model are bundled. Full styling requires access to the Tailwind CDN.

### `vfe-entry.jsx`
Entry point for the build process. Imports the main component and makes React/ReactDOM globally available.

### `build-vfe.js`
Build script that uses esbuild to compile the JSX component into a standalone HTML file.

## Building

See [BUILD.md](BUILD.md) for detailed build instructions.

Quick start:
```bash
cd examples/vfe
npm ci
npm run build
```

## Usage

### Compiled Version
Simply open `vfe-compiled.html` in any modern web browser.

### Development Version
The component can be used in a React project by importing `vfe.jsx`.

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
- `slider-demo.gif` - Demonstrates slider movements and parameter changes
- `sections-demo.gif` - Shows expanding/collapsing sections
- `manual-mode-demo.gif` - Manual mode interaction and suboptimal belief exploration
- `parameter-combinations.gif` - Different parameter combinations
- `full-demo.gif` - Complete interactive demonstration

The script uses Playwright to automate browser interactions, capture screenshots, and convert them to animated GIFs.

## Navigation

- [AGENTS.md](AGENTS.md) - Technical reference for VFE files
- [BUILD.md](BUILD.md) - Build instructions
- [../README.md](../../README.md) - Project overview
- [../../README.md](../../README.md) - Main project README
