<a href="../README.md"><img src="../.github/guide-copilot-cli.svg" alt="GitHub Copilot CLI guide" width="300"></a>

# Wiki Engine with GitHub Copilot CLI

**Best for:** organizations that already have GitHub Copilot. Using VS Code instead? See the [VS Code guide](vscode.md).

## What you need

- A GitHub Copilot plan, and [Copilot CLI](https://github.com/features/copilot/cli)
- Python 3.8+ for the engine

Install:

```bash
npm install -g @github/copilot
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then run `copilot`. Copilot reads `AGENTS.md` and `.github/copilot-instructions.md`.

## How it fits

The engine builds the pages, not GitHub Copilot CLI. Keep `python3 wiki.py` running, or run `python3 wiki.py ingest` after adding
documents. No model is used for that, so pages are the same whichever model you pick.

GitHub Copilot CLI is for asking questions and running the wiki commands. GitHub Copilot CLI has no project slash commands, so say it in plain words:

| Command | What it does |
|---|---|
| `Run python3 wiki.py ingest "raw/Technology/onboarding.docx"` | Build or rebuild that document's page |
| `Answer from the wiki, following AGENTS.md: how do we reset MFA?` | Answer with sources, saved to `outputs/` |
| `Run python3 wiki.py status` | What's waiting and what cannot be read |
| `Run python3 wiki.py lint and summarize it` | Health check |

## Choose the model

`/model` inside Copilot CLI, within what your organization allows. It changes how answers are worded, never the pages.

## Troubleshooting

| Problem | Fix |
|---|---|
| GitHub Copilot CLI doesn't follow the rules | Start it from inside the `wiki-engine` folder. |
| It writes or edits pages itself | Remind it to follow `AGENTS.md`: pages are built only by `python3 wiki.py ingest`. |
| Answers skip or reorder steps | Ask it to give every step from the page, in order, as `AGENTS.md` says. Try a stronger model for answers. |

[← Back to the README](../README.md)
