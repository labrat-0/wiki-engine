<div align="center">

<a href="https://github.com/labrat-0/wiki-engine"><img src=".github/hero.svg?v=202611291831" alt="Wiki Engine: drop in documents, get a wiki your team and your AI both use" width="100%"></a>

**Your team's knowledge, organized automatically.**<br>
Drop documents into a folder. An AI agent turns them into a clean, linked wiki that people can browse and agents can answer from.

[Get started](#get-started-in-5-minutes) · [Guides](#pick-where-youll-use-it) · [Teams agent](docs/copilot-studio.md) · [Foundry](docs/foundry.md) · [File types](#what-you-can-drop-in) · [Templates](#every-page-looks-the-same)

</div>

## Why teams use it

Every team has the same problem: the answers exist, but they're buried in PDFs, slide decks, spreadsheets and old docs nobody can find. Wiki Engine fixes that without a new platform to buy or learn.

- **It builds itself.** Drop a file into `raw/` and the wiki updates within a minute. No copying, no formatting, no tagging.
- **People and AI use the same wiki.** Staff browse it like any wiki. Agents answer questions from it and cite the page they used.
- **Works with the AI you already have.** Claude, Codex, GitHub Copilot, OpenCode, Grok, or your own. Switch any time; the wiki stays.
- **It cleans itself up.** A scheduled check finds broken links, orphan pages, gaps and contradictions before they pile up.
- **Your files stay yours.** Everything is plain Markdown in a folder you control: on your laptop, a file share or SharePoint. No database, no server, no lock-in.
- **Nothing gets lost.** Originals are never edited. Images and attachments stay linked and show up in the page.

<a href="#how-it-works"><img src=".github/flow.svg?v=202611291831" alt="How it works: drop files in raw, the agent builds the wiki, people read it and agents answer from it" width="100%"></a>

## Pick where you'll use it

Same engine everywhere. Pick where your team reads the wiki, the agent that builds it, and (optionally) the Microsoft agent that answers from it in Teams. Each guide is one page: setup, daily use, how to adapt it, and quick fixes.

**Read it in**

<a href="docs/obsidian.md" title="Obsidian guide"><img src=".github/guide-obsidian.svg?v=202611291831" alt="Obsidian" width="25%"></a><a href="docs/notion.md" title="Notion guide"><img src=".github/guide-notion.svg?v=202611291831" alt="Notion" width="25%"></a><a href="docs/sharepoint.md" title="SharePoint guide"><img src=".github/guide-sharepoint.svg?v=202611291831" alt="SharePoint" width="25%"></a><a href="docs/vscode.md" title="VS Code guide"><img src=".github/guide-vscode.svg?v=202611291831" alt="VS Code" width="25%"></a>

**Build it with**

<a href="docs/claude-code.md" title="Claude Code guide"><img src=".github/guide-claude-code.svg?v=202611291831" alt="Claude Code" width="25%"></a><a href="docs/codex.md" title="Codex guide"><img src=".github/guide-codex.svg?v=202611291831" alt="Codex" width="25%"></a><a href="docs/opencode.md" title="OpenCode guide"><img src=".github/guide-opencode.svg?v=202611291831" alt="OpenCode" width="25%"></a><a href="docs/copilot-cli.md" title="Copilot CLI guide"><img src=".github/guide-copilot-cli.svg?v=202611291831" alt="Copilot CLI" width="25%"></a>

**Turn it into an agent for Teams and Microsoft 365 Copilot**

<a href="docs/copilot-studio.md" title="Copilot Studio guide"><img src=".github/guide-copilot-studio.svg?v=202611291831" alt="Copilot Studio" width="25%"></a><a href="docs/foundry.md" title="Microsoft Foundry guide"><img src=".github/guide-foundry.svg?v=202611291831" alt="Microsoft Foundry" width="25%"></a>

Using something else? Any agent that can read `AGENTS.md` works: set `WIKI_AGENT_CMD` ([settings](#settings)).

## Get started in 5 minutes

**You need:** Python 3.8 or newer, and one AI agent installed on your computer:
[Claude Code](https://claude.com/product/claude-code), [Codex](https://developers.openai.com/codex/cli),
[GitHub Copilot CLI](https://github.com/features/copilot/cli), [OpenCode](https://opencode.ai) or Grok CLI.

### 1. Download it

Click the green **Code** button above → **Download ZIP**, and unzip it where you want the wiki to live.
Or, if you use Git:

```bash
git clone https://github.com/labrat-0/wiki-engine.git
```

### 2. Open a terminal in the `wiki-engine` folder

This matters: **always start in the `wiki-engine` folder**, the one that contains `AGENTS.md`. That file is how every agent knows the rules, so this is where the agent has to start.

| Windows | macOS | Linux |
|---|---|---|
| Open the folder in File Explorer, right-click an empty spot → **Open in Terminal** | Right-click the folder in Finder → **New Terminal at Folder** | Right-click the folder → **Open in Terminal** |

Check you're in the right place:

```bash
python3 wiki.py doctor      # Windows: py wiki.py doctor
```

It shows each folder, the agents it found, and which one it will use.

### 3. Start the engine

```bash
python3 wiki.py             # Windows: py wiki.py
```

Or double-click **`start.bat`** (Windows), **`start.command`** (macOS) or **`start.sh`** (Linux).
Leave it running. It watches `raw/` and builds the wiki as files arrive.

### 4. Drop in your documents

Copy files into the `raw/` folder. Put images and attachments in `raw/assets/`. That's it.
A sample file is already there, so you'll see your first wiki pages in about a minute.

## What you can drop in

<a href="#what-you-can-drop-in"><img src=".github/filetypes.svg?v=202611291831" alt="Files raw/ accepts: Markdown, text, HTML, PDF, Word, PowerPoint, Excel, CSV, JSON, plus images and video as assets" width="100%"></a>

| Type | Files | How it's read |
|---|---|---|
| Documents | `.md` `.txt` `.rtf` `.html` | Read directly |
| Word | `.docx` | Text is extracted automatically |
| PowerPoint | `.pptx` | Text is extracted slide by slide |
| Excel | `.xlsx` `.csv` | Sheets become tables |
| PDF | `.pdf` | Text is extracted (with `pdftotext` if installed), or read by the agent |
| Data | `.json` | Read directly |
| Images, video, other files | anything in `raw/assets/` | Kept and linked from the pages that mention them |

Originals are never changed. Extracted text goes to a hidden `.wiki-cache/` folder, and pages always cite the original file.

## Every page looks the same

The agent never pastes your documents in as they are. It rewrites each one onto a page template, so the whole wiki reads the same no matter which agent or model wrote it:

| Template | Used for | Required sections |
|---|---|---|
| `topic` | Concepts, projects, teams, overviews (the default) | Summary · Details · Related · Sources |
| `process` | How-tos and procedures | Summary · Steps · Related · Sources |
| `system` | Systems, tools, applications | Summary · What It Does · Related · Sources |
| `policy` | Rules people must follow | Summary · Scope · Rules · Related · Sources |

Every page also gets frontmatter (title, type, tags, sources, dates), links to related pages, and its images. One messy document can become several focused pages.
The health check flags any page that drifts from its template. **Make it yours:** edit the files in [`templates/`](templates/), or add your own (for example `runbook.md`). The checks follow your templates automatically.

## Ask questions

Open your agent **in the `wiki-engine` folder** and ask in plain words, or use `/query` in Claude Code, OpenCode and VS Code:

```bash
cd wiki-engine
claude                      # or: codex, opencode, copilot
> /query How do we set up a new hire's laptop?
```

The agent finds the right pages through `wiki/index.md`, answers with links to its sources, and saves the answer to `outputs/`.
Step-by-step for your setup: [Obsidian](docs/obsidian.md) · [Notion](docs/notion.md) · [SharePoint](docs/sharepoint.md) · [VS Code](docs/vscode.md) · [Claude Code](docs/claude-code.md) · [Codex](docs/codex.md) · [OpenCode](docs/opencode.md) · [Copilot CLI](docs/copilot-cli.md)

<a href="#pick-where-youll-use-it"><img src=".github/works-with.svg?v=202611291831" alt="Read it in Obsidian, Notion, SharePoint or GitHub. Run it with Claude Code, Codex, GitHub Copilot, OpenCode or Grok" width="100%"></a>

## Commands

**Engine** (run in the `wiki-engine` folder):

| Command | What it does |
|---|---|
| `python3 wiki.py` | Watch `raw/` and build the wiki as files arrive (same as `watch`) |
| `python3 wiki.py ingest` | Process everything waiting, once, then stop |
| `python3 wiki.py lint` | Health check now (the watcher also runs it weekly) |
| `python3 wiki.py export` | Notion-ready copy with images |
| `python3 wiki.py export --docx` | Word copies in `wiki-docx/` for Copilot Studio and Microsoft 365 Copilot |
| `python3 wiki.py status` | Which agent, what's waiting, when it last checked |
| `python3 wiki.py doctor` | Check the setup |

**Inside your agent** (built-in commands for Claude Code, OpenCode and Copilot in VS Code; with any other agent, just ask in words):

| Command | What it does |
|---|---|
| `/ingest raw/<file>` | Turn one file into wiki pages |
| `/query <question>` | Answer from the wiki, with sources |
| `/lint` | Full audit, including contradictions and duplicates |
| `/raw` | List files and show which are still waiting |
| `/export` | Notion-ready copy |
| `/help-wiki` | Commands and stats |

## Keeps itself healthy

Once a week (and after any `lint`), the engine checks for broken links, broken images, orphan pages, pages missing from the index, and files that were never processed. Then your agent reviews the wiki for contradictions, outdated claims and duplicate pages, and writes its findings to `wiki/log.md`.

The scheduled review **only reports and recommends**. It never deletes pages or rewrites content on its own.

The same check runs on GitHub on every push and every Monday (`.github/workflows/wiki-lint.yml`).

## Settings

All optional. Set them as environment variables before starting the engine.

| Setting | Default | What it does |
|---|---|---|
| `WIKI_AGENT` | first one found | Pick the agent: `claude`, `codex`, `opencode`, `copilot`, `grok` |
| `WIKI_AGENT_CMD` | | Use any other agent CLI, e.g. `"my-agent --prompt"` |
| `WIKI_POLL_SECONDS` | `10` | How often to check `raw/` for new files |
| `WIKI_LINT_DAYS` | `7` | Days between scheduled health checks |
| `WIKI_DOCX` | off | `1` refreshes the Word copies in `wiki-docx/` after every ingest ([Copilot Studio](docs/copilot-studio.md)) |

## Privacy

Wiki Engine is a folder and a Python script. It doesn't send data anywhere by itself and has no account or telemetry. When it hands a file to your AI agent, that agent's own terms apply. For sensitive material, use an agent your organization has approved, or a local model through OpenCode.

## FAQ

**Do I need to know how to code?** No. You copy files into a folder and read the result. The only command most people ever run is `python3 wiki.py`.

**What does it cost?** The engine is free and open source (MIT). Your AI agent is billed by its provider as usual.

**Can I edit the wiki by hand?** Yes. Pages are plain Markdown. The agent merges new information into existing pages instead of overwriting them.

**What if two documents disagree?** The page notes both positions and cites each source, and the health check flags the contradiction.

## How it works

| Folder | What lives there | Who writes it |
|---|---|---|
| `raw/` | Your source files, plus `raw/assets/` for images and attachments | You. Never edited by the engine. |
| `wiki/` | Linked pages with summaries, plus `index.md` and `log.md` | The agent |
| `outputs/` | Saved answers, reports and health checks | The agent |
| `AGENTS.md` | The rules every agent follows | Edit it to change how your wiki is written |

```
wiki-engine/
├── raw/                 your files (append-only) + raw/assets/
├── wiki/                the wiki: pages, index.md, log.md
├── outputs/             answers, reports, health checks
├── templates/           page templates: topic, process, system, policy (edit or add your own)
├── agents/              instructions for a Copilot Studio or Foundry agent
├── wiki-docx/           Word copies of the wiki (created by export --docx)
├── wiki.py              the engine: watch, ingest, lint, export, status, doctor
├── start.bat / .command / .sh   double-click to start
├── docs/                one guide per place: Obsidian, Notion, SharePoint, VS Code, Claude Code, Codex, OpenCode, Copilot CLI, Copilot Studio, Foundry
├── scripts/             wikilint.py (health check), export.py (Notion), docx_export.py (Word), scheduled-lint.sh (cron)
├── .claude/ .opencode/ .github/prompts/   commands for each agent
├── AGENTS.md            the rules, for every agent
└── CLAUDE.md            points Claude Code to AGENTS.md
```

<div align="center">

<a href="https://github.com/labrat-0"><img src=".github/ratlabs-footer.svg?v=202611291831" alt="Look well into thyself; there is a source of strength which will always spring up if thou wilt always look. Marcus Aurelius" width="100%"></a>

<sub>Built by <a href="https://github.com/labrat-0">Mick Donahue</a> at <a href="https://ratlabs.tech">RatLabs</a> · <a href="https://mickdonahue.io">write-ups</a> · MIT License</sub>

</div>
