# Building EFE Component

This directory contains a build script to compile the React JSX component (`efe.jsx`) into a standalone HTML file.

## Prerequisites

- Node.js 24.22.0 (pinned in `.nvmrc`; `package.json` declares `node >= 22`)
- npm

The tracked npm lockfile pins build dependencies, including the archive extractor used by Canvas.

## Building

`efe-compiled.html` is committed and published by GitHub Pages, so a rebuild must
reproduce it byte for byte. Use the pinned interpreter:

1. Install dependencies (no lifecycle scripts are needed to build):
```bash
cd examples/efe
mise exec node@24.22.0 -- npm ci --ignore-scripts
```

2. Run the build script:
```bash
mise exec node@24.22.0 -- npm run build
```

Or directly:
```bash
mise exec node@24.22.0 -- node build-efe.js
```

Building twice from the same lockfile produces an identical file. After changing
`efe.jsx` or bumping a dependency, rebuild and commit `efe-compiled.html`: the
`docs` gate arm (`python -m scripts.validate_repository`) fails when the committed
HTML's `lucide-react` version does not match `package-lock.json`.

## Output

The build process creates `efe-compiled.html` - a standalone HTML file that includes:
- React and ReactDOM (bundled)
- All component code (JSX transformed to JavaScript)
- Lucide React icons (bundled)
- Everything needed to run the app in a browser

## Usage

Simply open `efe-compiled.html` in any modern web browser. No server or build process needed - it's completely self-contained.

## How It Works

1. `efe-entry.jsx` - Entry point that imports the component and makes React/ReactDOM globally available
2. `build-efe.js` - Uses esbuild to bundle everything into a single JavaScript file
3. The bundled code is injected into an HTML template
4. The HTML file includes everything needed to run the React app
