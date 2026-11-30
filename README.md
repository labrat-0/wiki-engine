<div align="center">

<a href="https://ratlabs.tech"><img src="https://raw.githubusercontent.com/labrat-0/wiki-engine/main/.github/ratlabs-banner.svg?v=202611291802" alt="RatLabs · Wiki Engine" width="100%"></a>

![agents](https://img.shields.io/badge/agents-claude_%C2%B7_codex_%C2%B7_opencode_%C2%B7_copilot_%C2%B7_grok-24283b?style=for-the-badge&labelColor=1a1b26&color=24283b)
![viewer](https://img.shields.io/badge/viewer-obsidian_%C2%B7_notion_%C2%B7_sharepoint-24283b?style=for-the-badge&labelColor=1a1b26&color=24283b&logo=obsidian&logoColor=bb9af7)
![license](https://img.shields.io/badge/license-MIT-24283b?style=for-the-badge&labelColor=1a1b26&color=24283b)
[![ratlabs](https://img.shields.io/badge/ratlabs-lab-24283b?style=for-the-badge&labelColor=1a1b26&color=24283b)](https://ratlabs.tech)

</div>

A knowledge base that any team can feed and any agent can maintain. Drop documents into `raw/`,
and an agent compiles them into a cross-linked wiki, answers questions with citations, and keeps the
whole thing clean with scheduled lint runs. Every rule lives in one file, [`AGENTS.md`](AGENTS.md),
so you can swap the model or the agent at any time and the wiki keeps working.

Use it locally as an Obsidian vault, export it to Notion, or keep the folder in a SharePoint document
library so a whole department shares one wiki.

## Two ways to use it

| For people | For agents |
|---|---|
| Browse `wiki/` like a normal wiki: summaries first, headings, cross-links and images shown inline. | Ask a question and the agent finds the right pages through `index.md`, answers with citations, and saves the answer to `outputs/`. |
| Read it in Obsidian (graph view, backlinks), Notion, SharePoint or GitHub. | Works with any agent: Claude Code, Codex, OpenCode, Copilot, Grok, or your own. |
| Images live in `raw/assets/` and display in the page as standard Markdown. | Images carry alt text, so agents know what each one shows. |

## How it works

| Folder | What lives there | Who writes it |
|---|---|---|
| `raw/` | Source documents: notes, articles, exports, images, videos, scripts | You. Append-only; agents never edit it. |
| `wiki/` | Structured, cross-linked pages with frontmatter, plus `index.md` and `log.md` | The agent |
| `outputs/` | Saved answers, reports and lint audits, so nothing is lost in chat history | The agent |

1. **Ingest.** The agent reads a source in full, pulls out entities, concepts and facts, then creates or merges
   wiki pages, links them with `[[wikilinks]]`, keeps every image and file link, and updates the index and log.
2. **Query.** The agent finds the relevant pages through `index.md`, answers with citations, and saves the answer
   to `outputs/`. Good answers can be filed back into the wiki.
3. **Lint.** A check for broken links, orphan pages, missing index entries, unprocessed sources, contradictions,
   stale claims and duplicate pages. It runs on demand or on a schedule.

## Commands

The same six commands ship for each agent: `.claude/commands` (Claude Code), `.opencode/command` (OpenCode)
and `.github/prompts` (Copilot). Codex, Grok and other agents read `AGENTS.md` directly, so you can ask for the same thing in plain words.

| Command | What it does |
|---|---|
| `/ingest raw/<file>` | Compile a source into wiki pages |
| `/query <question>` | Answer from the wiki, with citations, saved to `outputs/` |
| `/lint` | Full audit: mechanical checks plus contradictions, gaps and duplication |
| `/raw [pattern]` | List sources and show which ones are not ingested yet |
| `/export` | Plain-Markdown copy with images, ready to import into Notion |
| `/help-wiki` | Commands and current stats |

## Quick start

```bash
git clone https://github.com/labrat-0/wiki-engine && cd wiki-engine
# try it with the sample source
claude          # or: codex, opencode, grok, or Copilot in VS Code
> /ingest raw/example-welcome.md
> /query What does the scheduled lint check?
```

Then open the folder as a vault in Obsidian and turn on Graph View to see the links.

## Any model, any agent

Nothing in the engine is tied to one vendor. The schema is plain Markdown and the checks are plain Python.

| Agent | How it picks up the rules |
|---|---|
| Claude Code | `CLAUDE.md` points to `AGENTS.md`; commands in `.claude/commands` |
| OpenCode | Reads `AGENTS.md`; commands in `.opencode/command`; use any model OpenCode supports, local ones included |
| Codex | Reads `AGENTS.md` |
| GitHub Copilot | `.github/copilot-instructions.md` plus prompt files in `.github/prompts` |
| Grok CLI or anything else | Point it at `AGENTS.md` |

## Scheduled lint

`scripts/wikilint.py` needs no model and no dependencies. It checks broken wikilinks, broken image and file links,
orphan pages, pages missing from the index, pages without frontmatter, and sources in `raw/` that were never ingested.

```bash
python3 scripts/wikilint.py                   # print the report
scripts/scheduled-lint.sh                     # save it to outputs/ and log it
AGENT=claude scripts/scheduled-lint.sh        # then a full agent audit (also: codex, opencode, grok, custom)
```

Put it on a timer so upkeep happens without anyone asking:

```cron
# every Monday at 07:00
0 7 * * 1  cd /path/to/wiki-engine && AGENT=claude scripts/scheduled-lint.sh
```

The GitHub Action in `.github/workflows/wiki-lint.yml` runs the mechanical lint on every push to `wiki/` or `raw/`
and every Monday. Scheduled agent runs only report and recommend; they never delete pages or rewrite content on their own.

## SharePoint

1. Put the `wiki-engine` folder in a SharePoint document library and sync it with OneDrive.
2. People add sources to `raw/` from SharePoint, Teams or File Explorer.
3. Whoever maintains the wiki runs ingest and lint from the synced folder (or on a schedule).
4. Everyone reads `wiki/` in SharePoint, in Obsidian on the synced folder, or through an agent pointed at the library.

## Notion

Obsidian reads `[[wikilinks]]`; Notion does not. The export script makes a plain-Markdown copy that any reader can open:

```bash
python3 scripts/export.py     # export/<date>/ with assets/, plus export/wiki-<date>.zip
```

In Notion, go to Settings → Import → Text & Markdown and pick the zip. Pages and images come in together.
Keep editing in `wiki/` and re-export when it changes.

## Images and assets

Put images, videos, PDFs and scripts in `raw/assets/`. Agents link them from wiki pages as standard Markdown,
`![Network diagram](../raw/assets/network-diagram.png)`, so they show up inline in Obsidian, GitHub, SharePoint
and (after export) Notion. The lint flags any link that points to a missing file.

## Obsidian setup

1. Open this folder as a vault.
2. Settings → Files and links: turn on Wikilinks.
3. Set the attachment folder to `raw/assets/` (optional).
4. Use Graph View to see how pages connect.

## Layout

```
wiki-engine/
├── raw/                 sources (append-only) + raw/assets/ for images and files
├── wiki/                agent-written pages, index.md, log.md
├── outputs/             saved answers, reports, lint audits
├── scripts/             wikilint.py (no model), scheduled-lint.sh, export.py (Notion and plain Markdown)
├── .claude/commands/    Claude Code commands
├── .opencode/command/   OpenCode commands
├── .github/             Copilot instructions + prompts, lint workflow
├── AGENTS.md            the schema: every rule, for every agent
└── CLAUDE.md            points Claude Code to AGENTS.md
```

<div align="center">

<a href="https://github.com/labrat-0"><img src="https://raw.githubusercontent.com/labrat-0/wiki-engine/main/.github/ratlabs-footer.svg?v=202611291802" alt="Look well into thyself; there is a source of strength which will always spring up if thou wilt always look. Marcus Aurelius" width="100%"></a>

<sub>Built by <a href="https://github.com/labrat-0">Mick Donahue</a> at <a href="https://ratlabs.tech">RatLabs</a> · <a href="https://mickdonahue.io">write-ups</a></sub>

</div>
