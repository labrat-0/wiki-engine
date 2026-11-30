<a href="../README.md"><img src="../.github/guide-claude-code.svg" alt="Claude Code guide" width="300"></a>

# Wiki Engine with Claude Code

**Best for:** the fastest setup. Claude Code reads PDFs and images directly and has every wiki command built in.

## What you need

- [Claude Code](https://claude.com/product/claude-code) (needs a Claude plan or API key)
- Python 3.8+ (for the automatic watcher)

Install:

```bash
curl -fsSL https://claude.ai/install.sh | bash          # macOS / Linux
irm https://claude.ai/install.ps1 | iex                 # Windows PowerShell
```

## Start in the right place

Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md` and `CLAUDE.md`), then:

```bash
claude
```

Claude Code reads `CLAUDE.md`, which points it to `AGENTS.md`. Approve the folder when it asks if you trust it.

## Two ways to run it

**Hands-off (recommended):** let the engine call Claude for every new file.

```bash
python3 wiki.py          # watches raw/, uses Claude automatically if it's installed
```

**Hands-on:** run commands yourself inside `claude`:

| Command | What it does |
|---|---|
| `/ingest raw/onboarding.docx` | Turn one file into wiki pages |
| `/query How do we reset MFA?` | Answer with sources, saved to `outputs/` |
| `/lint` | Full health check |
| `/raw` | What's waiting to be processed |
| `/export` | Notion-ready copy |
| `/help-wiki` | Commands and stats |

## Make it yours

- **Change how pages are written:** edit `AGENTS.md`.
- **Add a command:** copy a file in `.claude/commands/`, rename it, edit the text. The filename becomes the `/command`.
- **Force Claude when several agents are installed:** `WIKI_AGENT=claude python3 wiki.py`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Commands don't show up | Start `claude` from inside the `wiki-engine` folder. |
| Watcher says "no agent found" | Check `claude --version` works in the same terminal. |
| It keeps asking for permission | The watcher already allows only file read/write tools. Inside `claude`, approve once with "always allow". |

[← Back to the README](../README.md)
