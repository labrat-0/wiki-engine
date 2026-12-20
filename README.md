<div align="center">

<a href="https://github.com/labrat-0/wiki-engine"><img src=".github/hero.svg?v=202612121" alt="Wiki Engine: drop in documents, get a wiki your team and your AI both use" width="100%"></a>

**Your team's knowledge, organized automatically.**<br>
Drop Word, PDF and Markdown documents into a folder. The engine turns each one into a clean wiki page, in its original order, that people can browse and any AI agent can answer from.

[First-time guide](docs/getting-started.md) · [Get started](#get-started-in-5-minutes) · [Guides](#pick-where-youll-use-it) · [Writing documents](#writing-documents) · [Teams agent](copilot-studio/) · [Foundry](foundry/) · [File types](#what-you-can-drop-in) · [Templates](#every-page-looks-the-same)

</div>

## Why teams use it

Every team has the same problem: the answers exist, but they're buried in Word documents and PDFs nobody can find. Wiki Engine fixes that without a new platform to buy or learn.

- **It builds itself.** Drop a file into `raw/` and the wiki updates within a minute. Every heading, step, picture and table stays in the original order.
- **People and AI use the same wiki.** Staff browse it like any wiki. Agents answer questions from it and cite the page they used.
- **The same result with any AI.** Pages are built in code, so no model is needed to build them and switching models changes nothing. Claude, Codex, Copilot, OpenCode, Foundry or Copilot Studio can all answer from them.
- **It sorts itself.** Pages are grouped by department and section, from the folders you put documents in.
- **Your files stay yours.** Everything is plain Markdown in a folder you control: on your laptop, a file share or SharePoint. No database, no server, no lock-in.
- **Nothing gets lost.** Originals are never edited. Images and attachments stay linked and show up in the page.

<a href="#how-it-works"><img src=".github/flow.svg?v=202612121" alt="How it works: put approved documents in raw by department, the engine builds each page in order, people read it and agents answer from it" width="100%"></a>

## Who does what

| Role | Who | What they do |
|---|---|---|
| **Wiki owners** | A few approved people | Approve documents into `raw/`, run the engine, fix labels, set up the agents |
| **Readers** | Everyone, for the departments they have access to | Ask the agent questions, or read the pages. Read only |

Access is set with folder permissions, not in the engine: only owners can write to `raw/` and the `wiki-engine`
folder; only the engine writes `wiki/` and `wiki-docx/`; readers get Read on their department's folders.
Agents only read, so asking one questions can never change the wiki. How each platform keeps departments apart:
[Copilot Studio](copilot-studio/) follows each person's SharePoint permissions; [Foundry](foundry/) by who each
department's agent is shared with.

## The same pages with any model

The engine builds each page **in code**: no AI model writes pages, so the same document always gives the same page,
whichever AI you use to ask questions. A page is recorded only after a check confirms it holds every block of its
document, in order. Author, approver and date lines, page headers and footers, page numbers and separator lines are
left out and listed in `wiki/log.md`.

To set up an agent that answers from the wiki: **[Copilot Studio](copilot-studio/)** or **[Foundry](foundry/)**. Each folder has a step-by-step guide and the instructions to paste.

## Writing documents

**Folders do the sorting.** Put each document in its department's folder, and optionally a section folder inside it:

```
raw/Technology/Email/Reset a password.docx  ->  wiki/Technology/Email/reset-a-password.md  (department Technology, section Email)
raw/HR/Leave requests.pdf                   ->  wiki/HR/leave-requests.md                  (department HR)
```

`wiki/`, `wiki-docx/` and `wiki/index.md` follow the same folders, so each department's agent can be pointed at its own pages.

**Documents you already have:** no need to change them. Titles, types and summaries are guessed from the content.
To correct them, run `python3 wiki.py labels`, fix `labels.csv` in Excel, and run `python3 wiki.py ingest` again.

**New documents:** staff start from the Word template for the page type in [`source-templates/`](source-templates/)
(`process`, `system`, `policy`, `topic`), each with a filled-in example and [a one-page guide](source-templates/README.md) to hand out.
After changing `templates/`, run `python3 scripts/make_templates.py`.

## Pick where you'll use it

Same engine everywhere. Pick where your team reads the wiki, the agent you ask on your computer, and (optionally) the Microsoft agent that answers in Teams. Each guide is one page: setup, daily use, how to adapt it, and quick fixes.

**Read it in**

<a href="docs/obsidian.md" title="Obsidian guide"><img src=".github/guide-obsidian.svg?v=202612121" alt="Obsidian" width="25%"></a><a href="docs/notion.md" title="Notion guide"><img src=".github/guide-notion.svg?v=202612121" alt="Notion" width="25%"></a><a href="docs/sharepoint.md" title="SharePoint guide"><img src=".github/guide-sharepoint.svg?v=202612121" alt="SharePoint" width="25%"></a><a href="docs/vscode.md" title="VS Code guide"><img src=".github/guide-vscode.svg?v=202612121" alt="VS Code" width="25%"></a>

**Ask it with**

<a href="docs/claude-code.md" title="Claude Code guide"><img src=".github/guide-claude-code.svg?v=202612121" alt="Claude Code" width="25%"></a><a href="docs/codex.md" title="Codex guide"><img src=".github/guide-codex.svg?v=202612121" alt="Codex" width="25%"></a><a href="docs/opencode.md" title="OpenCode guide"><img src=".github/guide-opencode.svg?v=202612121" alt="OpenCode" width="25%"></a><a href="docs/copilot-cli.md" title="Copilot CLI guide"><img src=".github/guide-copilot-cli.svg?v=202612121" alt="Copilot CLI" width="25%"></a>

**Turn it into an agent for Teams and Microsoft 365 Copilot**

<a href="copilot-studio/" title="Copilot Studio guide"><img src=".github/guide-copilot-studio.svg?v=202612121" alt="Copilot Studio" width="25%"></a><a href="foundry/" title="Microsoft Foundry guide"><img src=".github/guide-foundry.svg?v=202612121" alt="Microsoft Foundry" width="25%"></a>

Using something else? Any agent that can read `AGENTS.md` and run a command works.

## Get started in 5 minutes

New to it? The **[first-time guide](docs/getting-started.md)** walks through everything below, step by step.

**You need:** Python 3.8 or newer, and `pdftohtml` (poppler-utils) for PDFs. An AI agent is only needed to ask questions:
[Claude Code](https://claude.com/product/claude-code), [Codex](https://developers.openai.com/codex/cli),
[GitHub Copilot CLI](https://github.com/features/copilot/cli), or [OpenCode](https://opencode.ai), or a Copilot Studio or Foundry agent.

### 1. Download it

Click the green **Code** button above → **Download ZIP**, and unzip it where you want the wiki to live.
The ZIP unzips as `wiki-engine-main`. Rename it to `wiki-engine`, or anything you like, such as `Team Wiki`: the name doesn't matter, as long as you open the terminal inside it.
Or, if you use Git:

```bash
git clone https://github.com/labrat-0/wiki-engine.git
```

### 2. Open a terminal in the `wiki-engine` folder

This matters: **always start in the `wiki-engine` folder**, the one that contains `AGENTS.md`. That file is how every agent knows the rules.

| Windows | macOS | Linux |
|---|---|---|
| Open the folder in File Explorer, right-click an empty spot → **Open in Terminal** | Right-click the folder in Finder → **New Terminal at Folder** | Right-click the folder → **Open in Terminal** |

Check you're in the right place:

```bash
python3 wiki.py doctor      # Windows: py wiki.py doctor
```

It checks each folder and whether PDFs can be read.

### 3. Start the engine

```bash
python3 wiki.py             # Windows: py wiki.py
```

Or double-click **`start.bat`** (Windows), **`start.command`** (macOS) or **`start.sh`** (Linux).
Leave it running. It watches `raw/` and builds the wiki as files arrive.

### 4. Drop in your documents

Copy Word, PDF and Markdown files into `raw/`, one folder per department (`raw/Technology/`, `raw/HR/`).
A sample file is already in `raw/Examples/`, so you'll see your first wiki page in a few seconds.

## What you can drop in

| Type | Files | How it's read |
|---|---|---|
| Word | `.docx` | Headings, numbered and bulleted steps, pictures, tables and links, in document order |
| PDF | `.pdf` | The same, rebuilt from the page layout (needs `pdftohtml` from poppler-utils). Scanned pages are refused: run OCR first |
| Markdown | `.md` | Front matter, headings, lists, code blocks, tables and pictures |

Anything else is skipped and listed by `python3 wiki.py status`, with what to do: save `.doc` and `.rtf` as `.docx`,
rename `.txt` to `.md`. PowerPoint and Excel are not supported yet.

When a department has both, ingest the Word file: PDFs only keep positions on a page, so their tables and headings are
rebuilt and can need a check. Pictures are taken out of Word and PDF files into `outputs/assets/`; keep that folder
when sharing or backing up the wiki. Originals are never changed.

## Every page looks the same

Every page follows a template from [`templates/`](templates/):

| Template | Used for | Sections |
|---|---|---|
| `process` | How-tos and procedures | Summary · When to Use · Before You Start · **Steps** · Troubleshooting · References · Related · Sources |
| `system` | Systems, tools, applications | Summary · **What It Does** · Who Uses It · Access · Common Tasks · References · Related · Sources |
| `policy` | Rules people must follow | Summary · **Scope** · **Rules** · Exceptions · References · Related · Sources |
| `topic` | Anything else | Summary · **Details** · Open Questions · References · Related · Sources |

Source headings with these names become the page's sections; every other heading stays where it is.
`wiki/index.md` lists every page by department, then section. Related lists pages that share a tag.

## Ask questions

Open your agent **in the `wiki-engine` folder** and ask in plain words, or use `/query` in Claude Code, OpenCode and VS Code:

```bash
cd wiki-engine
claude                      # or: codex, opencode, copilot
> /query How do we set up a new hire's laptop?
```

The agent finds the right pages through `wiki/index.md`, answers with links to its sources, and saves the answer to `outputs/`.
Step-by-step for your setup: [Obsidian](docs/obsidian.md) · [Notion](docs/notion.md) · [SharePoint](docs/sharepoint.md) · [VS Code](docs/vscode.md) · [Claude Code](docs/claude-code.md) · [Codex](docs/codex.md) · [OpenCode](docs/opencode.md) · [Copilot CLI](docs/copilot-cli.md)

<a href="#pick-where-youll-use-it"><img src=".github/works-with.svg?v=202612122" alt="Read it in Obsidian, Notion, SharePoint or GitHub. Ask it with Claude Code, Codex, GitHub Copilot, OpenCode, Copilot Studio or Foundry" width="100%"></a>

## Commands

**Engine** (run in the `wiki-engine` folder):

| Command | What it does |
|---|---|
| `python3 wiki.py` | Watch `raw/` and build the wiki as files arrive (same as `watch`) |
| `python3 wiki.py ingest` | Process everything waiting, once, then stop |
| `python3 wiki.py ingest "raw/Technology/Your Document.docx"` | Process only this file, check it, then stop; also works for re-ingestion |
| `python3 wiki.py labels` | Write `labels.csv` (title, type, summary, tags per file) to check in Excel |
| `python3 wiki.py show "raw/Technology/Your Document.docx"` | Show how the engine reads a document, block by block |
| `python3 wiki.py lint` | Health check now (the watcher also runs it weekly) |
| `python3 wiki.py asked "<question>" outputs/<answer>.md` | Log an answered question in `wiki/log.md` (agents do this after `/query`) |
| `python3 wiki.py export` | Notion-ready copy with images |
| `python3 wiki.py export --docx` | Word copies in `wiki-docx/` for Copilot Studio and Microsoft 365 Copilot |
| `python3 wiki.py status` | What's waiting, what cannot be read, when it last checked |
| `python3 wiki.py reset` | Start over: delete everything built from `raw/` (it asks first), then run `ingest` to rebuild |
| `python3 wiki.py doctor` | Check the setup |

**Inside your agent** (built-in commands for Claude Code, OpenCode and Copilot in VS Code; with any other agent, just ask in words):

| Command | What it does |
|---|---|
| `/ingest raw/<file>` | Runs `python3 wiki.py ingest` on it |
| `/query <question>` | Answer from the wiki, with sources |
| `/lint` | Runs the health check and summarizes it |
| `/raw` | List files and show which are still waiting |
| `/export` | Notion-ready copy |
| `/help-wiki` | Commands and stats |

## Keeps itself healthy

Once a week (and on any `lint`), the engine checks for broken links and pictures, pages missing from the index,
pages whose document is gone (after a folder is renamed, for example), documents never processed and files it
cannot read. It also lists pages that may cover the same thing, so their steps or rules may disagree; documents
whose header dates (such as "Last reviewed:") are over a year old; and questions the wiki could not answer.
The report goes to `outputs/`. It only reports; it never deletes pages.

The same check runs on GitHub on every push and every Monday (`.github/workflows/wiki-lint.yml`).

## Settings

All optional. Set these as environment variables before starting the engine.

| Setting | Default | What it does |
|---|---|---|
| `WIKI_DOCX` | off | `1` refreshes the Word copies in `wiki-docx/` after every ingest ([Copilot Studio](copilot-studio/)) |
| `WIKI_REQUIRE_LABELS` | off | `1` refuses documents with no department folder or whose labels would only be guessed |
| `WIKI_KEEP_HEADERS` | off | `1` keeps author, date and separator lines on the page |
| `WIKI_POLL_SECONDS` | `10` | How often to check `raw/` for new files |
| `WIKI_LINT_DAYS` | `7` | Days between scheduled health checks |

Rules such as which header labels are left out live in [`scripts/rules.py`](scripts/rules.py).
How the code fits together: [docs/how-it-works.md](docs/how-it-works.md).

## Privacy

Wiki Engine is a folder and a Python script. Building the wiki sends nothing anywhere: no AI, no account, no telemetry. When people ask an agent questions, that agent's own terms apply. For sensitive material, use an agent your organization has approved, or a local model through OpenCode. Running it with real documents, and how to report a security problem: [SECURITY.md](SECURITY.md).

## FAQ

**Do I need to know how to code?** No. Most people only ask the agent. Wiki owners copy approved files into a folder and run `python3 wiki.py`.

**What does it cost?** The engine is free and open source (MIT). Your AI agent is billed by its provider as usual.

**Can I edit the wiki by hand?** Edit the source document instead. Built pages are rebuilt whenever their document changes, so hand edits to them are lost.

**Something went badly wrong. Can I start over?** Yes: `python3 wiki.py reset` deletes everything built (it asks first), keeps `raw/` and `labels.csv`, and `python3 wiki.py ingest` rebuilds every page. To remove documents themselves, delete them from `raw/` yourself: no agent ever changes `raw/`.

**What if two documents disagree?** Each keeps its own page, labeled with its department. The answering agent shows both and names each department.

## How it works

| Folder | What lives there | Who writes it |
|---|---|---|
| `raw/` | Your Word, PDF and Markdown files, one folder per department | You. Never edited by the engine. |
| `wiki/` | One page per document, plus `index.md` and `log.md` | `wiki.py` |
| `outputs/` | Saved answers, reports, health checks and pictures taken out of documents | Agents and `wiki.py` |
| `AGENTS.md` | The rules every agent follows when asked questions | Wiki owners |

```
wiki-engine/
├── raw/                 your documents, one folder per department (never changed by the engine)
├── wiki/                the wiki: pages, index.md, log.md
├── outputs/             answers, reports, health checks
├── templates/           page templates: topic, process, system, policy (edit or add your own)
├── copilot-studio/      guide + instructions for Copilot Studio agents (department agents, router)
├── foundry/             guide + instructions for Foundry agents
├── wiki-docx/           Word copies of the wiki (created by export --docx)
├── wiki.py              the engine: watch, ingest, show, labels, lint, asked, export, status, reset, doctor
├── start.bat / .command / .sh   double-click to start
├── docs/                first-time guide, and guides for the CLI agents and readers: Claude Code, Codex, OpenCode, Copilot CLI, Obsidian, Notion, SharePoint, VS Code
├── scripts/             sources.py (readers), build.py (pages), order.py (checks), info.py (labels), wikilint.py, exports
├── source-templates/    Word templates for new documents
├── tests/               tests on made-up documents: python3 -m unittest discover tests
├── labels.csv           labels for documents that have none (python3 wiki.py labels)
├── .claude/ .opencode/ .github/prompts/   commands for each agent
└── AGENTS.md            the rules, read by every agent (Claude Code, Codex, OpenCode, Copilot...)
```

<div align="center">

<a href="https://github.com/labrat-0"><img src=".github/ratlabs-footer.svg?v=202612121" alt="Look well into thyself; there is a source of strength which will always spring up if thou wilt always look. Marcus Aurelius" width="100%"></a>

<sub>Built by <a href="https://github.com/labrat-0">Mick Donahue</a> at <a href="https://ratlabs.tech">RatLabs</a> · <a href="https://mickdonahue.io">write-ups</a> · MIT License</sub>

</div>
