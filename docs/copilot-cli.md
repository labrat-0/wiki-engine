<a href="../README.md"><img src="../.github/guide-copilot-cli.svg" alt="GitHub Copilot CLI guide" width="300"></a>

# Wiki Engine with GitHub Copilot CLI

**Best for:** organizations that already pay for GitHub Copilot and want the wiki run from the terminal.
Using VS Code instead? See the [VS Code guide](vscode.md).

## What you need

- A GitHub Copilot plan, and [Copilot CLI](https://github.com/features/copilot/cli)
- Python 3.8+ (for the automatic watcher)

Install:

```bash
npm install -g @github/copilot
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then:

```bash
copilot
```

Trust the folder when asked. Copilot reads `AGENTS.md` and `.github/copilot-instructions.md`.

## Two ways to run it

**Hands-off (recommended):**

```bash
WIKI_AGENT=copilot python3 wiki.py    # Windows PowerShell: $env:WIKI_AGENT="copilot"; py wiki.py
```

**Hands-on:** say what you want in plain words:

| Say this | What happens |
|---|---|
| `Ingest raw/onboarding.docx following AGENTS.md` | Turns the file into wiki pages |
| `Answer from the wiki: how do we reset MFA? Save it to outputs/` | Answer with sources |
| `Run the Lint Workflow in AGENTS.md` | Full health check |
| `Run python3 scripts/export.py` | Notion-ready copy |

## Make it yours

- **Rules:** edit `AGENTS.md`. Copilot reads it on every start.
- **Your organization's policy** applies as usual: Copilot uses the models and settings your admin allows.

## Troubleshooting

| Problem | Fix |
|---|---|
| Copilot doesn't follow the rules | Start it from inside the `wiki-engine` folder. |
| Watcher uses a different agent | Set `WIKI_AGENT=copilot`. |

[← Back to the README](../README.md)
