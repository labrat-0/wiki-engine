<a href="../README.md"><img src="../.github/guide-opencode.svg" alt="OpenCode guide" width="300"></a>

# Wiki Engine with OpenCode

**Best for:** choosing your own model, including local models that never leave your machine. Good for sensitive material.

## What you need

- [OpenCode](https://opencode.ai), connected to any provider it supports (or a local model, for example through Ollama)
- Python 3.8+ (for the automatic watcher)

Install:

```bash
curl -fsSL https://opencode.ai/install | bash     # or: npm install -g opencode-ai
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then:

```bash
opencode
```

OpenCode reads `AGENTS.md` and loads the wiki commands from `.opencode/command/`.

## Two ways to run it

**Hands-off (recommended):**

```bash
WIKI_AGENT=opencode python3 wiki.py    # Windows PowerShell: $env:WIKI_AGENT="opencode"; py wiki.py
```

The watcher uses whatever model OpenCode is set to.

**Hands-on,** inside `opencode`:

| Command | What it does |
|---|---|
| `/ingest raw/onboarding.docx` | Turn one file into wiki pages |
| `/query How do we reset MFA?` | Answer with sources, saved to `outputs/` |
| `/lint` | Full health check |
| `/raw` | What's waiting to be processed |
| `/export` | Notion-ready copy |

## Make it yours

- **Switch models any time** with `/models`. The wiki keeps working because every rule lives in `AGENTS.md`.
- **Keep data local:** point OpenCode at a local model, and nothing leaves your computer.
- **Add a command:** copy a file in `.opencode/command/`, rename it, edit the text.

## Troubleshooting

| Problem | Fix |
|---|---|
| Commands missing | Start `opencode` from inside the `wiki-engine` folder. |
| Weak results from a small local model | Use a larger model for ingest, and keep the small one for questions. |

[← Back to the README](../README.md)
