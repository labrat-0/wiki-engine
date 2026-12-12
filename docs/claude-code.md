<a href="../README.md"><img src="../.github/guide-claude-code.svg" alt="Claude Code guide" width="300"></a>

# Wiki Engine with Claude Code

**Best for:** the fastest setup: every wiki command is built in.

## What you need

- [Claude Code](https://claude.com/product/claude-code) (a Claude plan or API key)
- Python 3.8+ for the engine

Install:

```bash
curl -fsSL https://claude.ai/install.sh | bash          # macOS / Linux
irm https://claude.ai/install.ps1 | iex                 # Windows PowerShell
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then run `claude`. Claude Code reads `AGENTS.md` by itself (it needs a recent version; update with `claude update` if the wiki commands don't follow the rules). Approve the folder when it asks if you trust it.

## How it fits

The engine builds the pages, not Claude Code. Keep `python3 wiki.py` running, or run `python3 wiki.py ingest` after adding
documents. No model is used for that, so pages are the same whichever model you pick.

Claude Code is for asking questions and running the wiki commands. Inside `claude`:

| Command | What it does |
|---|---|
| `/ingest raw/Technology/onboarding.docx` | Build or rebuild that document's page |
| `/query How do we reset MFA?` | Answer from the wiki, with sources, saved to `outputs/` |
| `/raw` | What's waiting and what cannot be read |
| `/lint` | Health check |
| `/export` | Notion-ready copy |

## Choose the model

`/model` inside Claude Code. It changes how answers are worded, never the pages.

## Troubleshooting

| Problem | Fix |
|---|---|
| Claude Code doesn't follow the rules | Start it from inside the `wiki-engine` folder. |
| It writes or edits pages itself | Remind it to follow `AGENTS.md`: pages are built only by `python3 wiki.py ingest`. |
| Answers skip or reorder steps | Ask it to give every step from the page, in order, as `AGENTS.md` says. Try a stronger model for answers. |

[← Back to the README](../README.md)
