<a href="../README.md"><img src="../.github/guide-codex.svg" alt="Codex guide" width="300"></a>

# Wiki Engine with Codex

**Best for:** teams on ChatGPT plans or the OpenAI API. Codex reads `AGENTS.md` automatically, so it knows the rules the moment it starts.

## What you need

- [Codex CLI](https://developers.openai.com/codex/cli) (sign in with ChatGPT or an API key)
- Python 3.8+ (for the automatic watcher)

Install:

```bash
npm install -g @openai/codex        # or: brew install --cask codex
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md`), then:

```bash
codex
```

## Two ways to run it

**Hands-off (recommended):**

```bash
WIKI_AGENT=codex python3 wiki.py    # Windows PowerShell: $env:WIKI_AGENT="codex"; py wiki.py
```

**Hands-on:** Codex has no project slash commands, so just say what you want:

| Say this | What happens |
|---|---|
| `Ingest raw/onboarding.docx following AGENTS.md` | Turns the file into wiki pages |
| `Answer from the wiki: how do we reset MFA? Save it to outputs/` | Answer with sources |
| `Run the Lint Workflow in AGENTS.md` | Full health check |
| `Run python3 scripts/export.py` | Notion-ready copy |

**Optional slash commands:** copy the command files into your Codex prompts folder, and use them as `/prompts:ingest`, `/prompts:query` and so on:

```bash
mkdir -p ~/.codex/prompts && cp .claude/commands/*.md ~/.codex/prompts/
```

## Make it yours

- **Rules:** edit `AGENTS.md`. Codex reads it on every start.
- **Model:** pick it in Codex as usual. The wiki doesn't depend on the model.

## Troubleshooting

| Problem | Fix |
|---|---|
| Codex doesn't follow the rules | Start it from inside the `wiki-engine` folder so it finds `AGENTS.md`. |
| Watcher uses a different agent | Set `WIKI_AGENT=codex` (see above). |

[← Back to the README](../README.md)
