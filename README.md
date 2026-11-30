<div align="center">

<a href="https://github.com/labrat-0/wiki-engine"><img src=".github/hero.svg?v=202611291814" alt="Wiki Engine: drop in documents, get a wiki your team and your AI both use" width="100%"></a>

**Your team's knowledge, organized automatically.**<br>
Drop documents into a folder. An AI agent turns them into a clean, linked wiki that people can browse and agents can answer from.

[Get started](#get-started-in-5-minutes) · [Obsidian](#read-it-in-obsidian) · [Notion](#read-it-in-notion) · [SharePoint](#share-it-on-sharepoint) · [Ask questions](#ask-questions)

</div>

## Why teams use it

Every team has the same problem: the answers exist, but they're buried in PDFs, slide decks, spreadsheets and old docs nobody can find. Wiki Engine fixes that without a new platform to buy or learn.

- **It builds itself.** Drop a file into `raw/` and the wiki updates within a minute. No copying, no formatting, no tagging.
- **People and AI use the same wiki.** Staff browse it like any wiki. Agents answer questions from it and cite the page they used.
- **Works with the AI you already have.** Claude, Codex, GitHub Copilot, OpenCode, Grok, or your own. Switch any time; the wiki stays.
- **It cleans itself up.** A scheduled check finds broken links, orphan pages, gaps and contradictions before they pile up.
- **Your files stay yours.** Everything is plain Markdown in a folder you control: on your laptop, a file share or SharePoint. No database, no server, no lock-in.
- **Nothing gets lost.** Originals are never edited. Images and attachments stay linked and show up in the page.

<a href="#how-it-works"><img src=".github/flow.svg?v=202611291814" alt="How it works: drop files in raw, the agent builds the wiki, people read it and agents answer from it" width="100%"></a>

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

## Read it in Obsidian

[Obsidian](https://obsidian.md) is free and gives you the best view: clickable links, backlinks and a graph of how everything connects.

1. Open Obsidian → **Open folder as vault** → choose the **`wiki-engine`** folder (the whole folder, so images in `raw/assets/` show up).
2. **Settings → Files and links** → turn on **Use [[Wikilinks]]**, and set **Default location for new attachments** to `raw/assets`.
3. Open **`wiki/index.md`** to start browsing, or press **Ctrl/Cmd + G** for the graph view.

## Read it in Notion

Notion doesn't understand Obsidian-style `[[links]]`, so the engine exports a Notion-ready copy:

```bash
python3 wiki.py export
```

1. This creates `export/wiki-<date>.zip` with every page and image.
2. In Notion, open **Import** (in the sidebar, or under **Settings**) → **Text & Markdown** → choose the zip.
3. Your pages arrive with working links and images. Re-export whenever the wiki changes; keep editing in `wiki/`.

## Share it on SharePoint

1. Put the `wiki-engine` folder in a SharePoint document library and click **Sync** to sync it with OneDrive.
2. Run the engine from the synced folder on one computer (the maintainer's, or an always-on machine).
3. Anyone can add files to `raw/` from SharePoint, Teams or File Explorer. The engine waits until a file has finished syncing before reading it.
4. Everyone reads `wiki/` in SharePoint, in Obsidian on the synced folder, or by asking an agent.

## Ask questions

Open your agent **in the `wiki-engine` folder** and ask in plain words:

```bash
cd wiki-engine
claude                      # or: codex, opencode, copilot, grok
> /query How do we set up a new hire's laptop?
```

The agent finds the right pages through `wiki/index.md`, answers with links to its sources, and saves the answer to `outputs/` so it isn't lost in chat history.

<a href="#ask-questions"><img src=".github/works-with.svg?v=202611291814" alt="Read it in Obsidian, Notion, SharePoint or GitHub. Run it with Claude Code, Codex, GitHub Copilot, OpenCode or Grok" width="100%"></a>

## Commands

**Engine** (run in the `wiki-engine` folder):

| Command | What it does |
|---|---|
| `python3 wiki.py` | Watch `raw/` and build the wiki as files arrive (same as `watch`) |
| `python3 wiki.py ingest` | Process everything waiting, once, then stop |
| `python3 wiki.py lint` | Health check now (the watcher also runs it weekly) |
| `python3 wiki.py export` | Notion-ready copy with images |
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
├── wiki.py              the engine: watch, ingest, lint, export, status, doctor
├── start.bat / .command / .sh   double-click to start
├── scripts/             wikilint.py (health check), export.py (Notion), scheduled-lint.sh (cron)
├── .claude/ .opencode/ .github/prompts/   commands for each agent
├── AGENTS.md            the rules, for every agent
└── CLAUDE.md            points Claude Code to AGENTS.md
```

<div align="center">

<a href="https://github.com/labrat-0"><img src=".github/ratlabs-footer.svg?v=202611291814" alt="Look well into thyself; there is a source of strength which will always spring up if thou wilt always look. Marcus Aurelius" width="100%"></a>

<sub>Built by <a href="https://github.com/labrat-0">Mick Donahue</a> at <a href="https://ratlabs.tech">RatLabs</a> · <a href="https://mickdonahue.io">write-ups</a> · MIT License</sub>

</div>
