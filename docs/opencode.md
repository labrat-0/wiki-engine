<a href="../README.md"><img src="../.github/guide-opencode.svg" alt="OpenCode guide" width="300"></a>

# Wiki Engine with OpenCode

**Best for:** choosing your own model, including local models that never leave your machine.

## What you need

- [OpenCode](https://opencode.ai), connected to any provider it supports, or a local model
- Python 3.8+ for the engine

Install:

```bash
curl -fsSL https://opencode.ai/install | bash     # or: npm install -g opencode-ai
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then run `opencode`. OpenCode reads `AGENTS.md` and the commands in `.opencode/command/`.

## How it fits

The engine builds the pages, not OpenCode. Keep `python3 wiki.py` running, or run `python3 wiki.py ingest` after adding
documents. No model is used for that, so pages are the same whichever model you pick.

OpenCode is for asking questions and running the wiki commands. Inside `opencode`:

| Command | What it does |
|---|---|
| `/ingest raw/Technology/onboarding.docx` | Build or rebuild that document's page |
| `/query How do we reset MFA?` | Answer from the wiki, with sources, saved to `outputs/` |
| `/raw` | What's waiting and what cannot be read |
| `/lint` | Health check |
| `/export` | Notion-ready copy |

## Choose the model

`/models` inside OpenCode (`opencode models` lists them from a terminal). A local model keeps every question on your computer. It changes how answers are worded, never the pages.

## Troubleshooting

| Problem | Fix |
|---|---|
| OpenCode doesn't follow the rules | Start it from inside the `wiki-engine` folder. |
| It writes or edits pages itself | Remind it to follow `AGENTS.md`: pages are built only by `python3 wiki.py ingest`. |
| Answers skip or reorder steps | Ask it to give every step from the page, in order, as `AGENTS.md` says. Try a stronger model for answers. |

[← Back to the README](../README.md)
