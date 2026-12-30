# Curriculum Generator GUI

The START project includes a lightweight browser-based GUI for generating custom Active Inference curricula without needing to use the command line.

## Quick Start

```bash
uv run python -m learning.curriculum_creation.generate_curriculum_gui
```

This launches a local HTTP server (default: `http://127.0.0.1:8765`) and opens your default browser.

## GUI Features

- **Domain selection**: Choose from configured domains or enter a custom domain
- **Entity selection**: Choose from configured entities or enter a custom entity with optional description
- **Language selection**: Choose from configured languages or enter a custom language
- **Live progress**: Real-time progress bar, stage name, ETA estimate
- **Results summary**: After completion, shows success/failure counts per pipeline stage
- **Security boundary**: Loopback-only by default; remote binding requires both
  `--allow-remote` and an explicit authentication token

## How It Works

The GUI server's own code introduces no third-party dependencies beyond the
project's existing pipeline dependencies (which the shared orchestrator
already requires); its HTTP/UI layer uses only the Python standard library.
It:

1. Serves an HTML/CSS/JS frontend from a built-in HTTP server
2. Accepts form input (domain, entity, language, entity description)
3. Spawns a background thread running the `CurriculumOrchestrator` from `generate_custom_curriculum.py`
4. Polls a `/status` endpoint every second for live updates
5. Displays results when the pipeline completes

## Pipeline Stages

The GUI runs all five stages of the pipeline:

1. **Domain Research** (25%) — Analyzes the domain using Perplexity API
2. **Entity Research** (25%) — Researches the target audience using Perplexity API
3. **Curriculum Generation** (30%) — Generates curriculum content using OpenRouter API
4. **Visualization** (10%) — Creates charts and Mermaid diagrams
5. **Translation** (10%) — Translates to the target language using OpenRouter API

## Command-Line Arguments

| Argument | Description | Default |
|----------|-------------|---------|
| `--host` | Server host address | `127.0.0.1` |
| `--port` | Server port | `8765` |
| `--no-browser` | Don't auto-open browser | `False` |
| `--allow-remote` | Opt into non-loopback binding | `False` |
| `--auth-token` | Require a GUI access token for every API request | unset |

Example:
```bash
uv run python -m learning.curriculum_creation.generate_curriculum_gui --port 9000 --no-browser
```

## Connecting from another computer

Prefer a private, encrypted tunnel to the default loopback listener. The
built-in server speaks plain HTTP. Anyone who can read that traffic could
recover a token and start a run that consumes provider credits. Do not
expose the server directly to the public Internet.

For a non-loopback bind, set `--host` to the interface address or hostname,
pass `--allow-remote` and provide a separate high-entropy `--auth-token`.
Use printable ASCII with no leading or trailing spaces. Keep the token out
of URLs and logs. Command-line arguments may be visible to other local users.
Do not use a provider API key as the GUI token.

Open the server's HTTP address and port. With a wildcard bind, use the
receiving interface's address. For a named host, use the name supplied to
`--host`. Enter the token in **GUI access token** and choose **Connect**.
The page keeps it in memory and sends it as `X-START-Token` on each API
request. Reloading clears it. A rejected token returns you to the login
form. The same flow applies if you set a token on a loopback listener.

Browser POSTs must use the same scheme, host and port as the page. The
server checks the origin against the request and listening address. It
does not trust forwarded host headers. If you use a tunnel, preserve the
listening port and open the page using a host the server accepts.
Command-line clients can send
`X-START-Token` directly without browser origin headers.

## API Endpoints

Only the static page is public when a token is configured. The API requires the token even for reads.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/`, `/index.html` | GET | Serves the HTML shell with no run data or token |
| `/options` | GET | Returns available domains, entities, languages as JSON |
| `/status` | GET | Returns current pipeline progress, completion, error, and run-lock state as JSON |
| `/results` | GET | Returns an escaped HTML summary of completed run |
| `/start` | POST | Starts a pipeline run with form data |
| `/cancel` | POST | Requests cancellation of the active run |

## Notes

- The GUI requires the same API keys as the CLI pipeline (`PERPLEXITY_API_KEY`, `OPENROUTER_API_KEY`)
- Only one pipeline run can be active at a time
- Custom domains, entities, and languages entered in the text fields are accepted after strict string, length, and path-safety validation
- Entity descriptions are optional but improve research quality for custom entities
- `/start` rejects malformed JSON, non-string fields, oversized fields, and unsafe path-like values before starting a worker
- Responses include no API keys, prompt bodies, or local filesystem paths; errors are redacted and bounded
- Use `/cancel` for cooperative cancellation; shutdown also signals the worker cancellation event
