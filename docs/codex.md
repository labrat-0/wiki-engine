<a href="../README.md"><img src="../.github/guide-codex.svg" alt="Codex guide" width="300"></a>

# Wiki Engine with Codex

**Best for:** teams on ChatGPT plans or the OpenAI API. Codex reads `AGENTS.md` by itself.

## What you need

- [Codex CLI](https://developers.openai.com/codex/cli) (sign in with ChatGPT or an API key)
- Python 3.8+ for the engine

Install:

```bash
npm install -g @openai/codex        # or: brew install --cask codex
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then run `codex`. Codex reads `AGENTS.md` when it starts.

## How it fits

The engine builds the pages, not Codex. Keep `python3 wiki.py` running, or run `python3 wiki.py ingest` after adding
documents. No model is used for that, so pages are the same whichever model you pick.

Codex is for asking questions and running the wiki commands. Codex has no project slash commands, so say it in plain words:

| Command | What it does |
|---|---|
| `Run python3 wiki.py ingest "raw/Technology/onboarding.docx"` | Build or rebuild that document's page |
| `Answer from the wiki, following AGENTS.md: how do we reset MFA?` | Answer with sources, saved to `outputs/` |
| `Run python3 wiki.py status` | What's waiting and what cannot be read |
| `Run python3 wiki.py lint and summarize it` | Health check |

## Choose the model

`/model` inside Codex. It changes how answers are worded, never the pages.

## Troubleshooting

| Problem | Fix |
|---|---|
| Codex doesn't follow the rules | Start it from inside the `wiki-engine` folder. |
| It writes or edits pages itself | Remind it to follow `AGENTS.md`: pages are built only by `python3 wiki.py ingest`. |
| Answers skip or reorder steps | Ask it to give every step from the page, in order, as `AGENTS.md` says. Try a stronger model for answers. |

[← Back to the README](../README.md)
