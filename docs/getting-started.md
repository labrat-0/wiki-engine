# Getting started: a first-time guide

Put your department's Word, PDF and Markdown documents in a folder. The engine turns each one into a wiki page in
the same order as the original, with its pictures under the right steps. People browse the pages, and an AI agent
answers questions from them.

```
raw/  (your documents)  ->  labels  ->  wiki.py builds pages in code  ->  wiki/ (pages + index)  ->  agent answers with sources
```

No AI model builds the pages. The engine does it in code, so the same document always gives the same page,
whichever AI you later use to ask questions.

1. [What you need](#1-what-you-need) · 2. [Set up](#2-set-up) · 3. [Add documents](#3-add-documents) ·
4. [Labels](#4-labels-title-type-summary-tags) · 5. [Build](#5-build-the-wiki) · 6. [Check](#6-check-the-result) ·
7. [Read](#7-read-the-wiki) · 8. [Ask questions](#8-ask-questions) · 9. [Keep it current](#9-keep-it-current) ·
10. [Templates for staff](#10-templates-for-staff-writing-documents) · [Commands](#commands) · [When a document is refused](#when-a-document-is-refused)

## 1. What you need

| Item | Why |
|---|---|
| Python 3.8 or newer | Runs the engine. Nothing else to install for Word and Markdown. |
| `pdftohtml` (part of poppler-utils) | Only for PDFs. Linux: install `poppler-utils`. macOS: `brew install poppler`. Windows: install Poppler and add its `bin` folder to PATH. |
| An AI agent (optional) | Only for asking questions: Claude Code, Codex, OpenCode or Copilot CLI on your computer, or a Copilot Studio or Foundry agent. |

Wiki owners (a few approved people) run the engine; everyone else only reads or asks the agent.
See [Who does what](../README.md#who-does-what).

## 2. Set up

1. Download the `wiki-engine` folder and put it where the wiki should live: your computer, a file share, or a
   SharePoint library synced with OneDrive.
   Downloaded as a ZIP from GitHub, it unzips as `wiki-engine-main`. Rename it to `wiki-engine`, or anything you
   like, such as `Team Wiki`: the name doesn't matter, as long as you open the terminal inside it.
2. Open a terminal **in the `wiki-engine` folder** (the one with `AGENTS.md` in it).
   - Windows: open the folder in File Explorer, right-click an empty spot, **Open in Terminal**.
   - macOS: right-click the folder in Finder, **New Terminal at Folder**.
3. Check the setup. It checks the folders and tells you whether PDFs can be read:

   ```bash
   python3 wiki.py doctor        # Windows: py wiki.py doctor
   ```

## 3. Add documents

Put each department's documents in its own folder inside `raw/`, and optionally a section folder inside that.
The folder names become the department and section on every page, and the wiki uses the same folders:

```
raw/Technology/Email/Reset a password.docx  ->  wiki/Technology/Email/reset-a-password.md
raw/Technology/Printer setup.pdf            ->  wiki/Technology/printer-setup.md
raw/HR/Leave requests.docx                  ->  wiki/HR/leave-requests.md
```

Because the folders carry through, each department's agent can be pointed at just its own pages. If you rename a
folder, run `python3 wiki.py ingest`: new pages are built under the new name, and the health check lists the old
pages so you can delete them.

| Format | What is kept |
|---|---|
| Word `.docx` | Headings, numbered and bulleted steps, pictures under their step, tables, links. The best format. |
| PDF `.pdf` | The same, rebuilt from the page layout. Page headers, footers and page numbers are removed. Use the Word original when you have both. |
| Markdown `.md` | Headings, lists, code blocks, tables, pictures. Front matter at the top becomes the page's labels. |

Anything else is skipped. Save `.doc` and `.rtf` as `.docx`, rename `.txt` to `.md`. Scanned PDFs need OCR first.
PowerPoint and Excel are not supported. Originals in `raw/` are never changed.

## 4. Labels: title, type, summary, tags

The department comes from the folder. Each page also has a title, a type (`process`, `system`, `policy` or `topic`),
a summary and optional tags. They are guessed from the document; to correct them without editing the documents:

```bash
python3 wiki.py labels
```

1. This writes `labels.csv`: one row per document, with its guessed title, type and summary.
2. Open it in Excel. Correct titles, set the type (`process` for anything with steps), and add tags such as `outlook, email`.
3. Save it as CSV. Changing a row later rebuilds that page.

This step is optional. Without it, titles and types are guessed, and the log says so.

## 5. Build the wiki

```bash
python3 wiki.py ingest        # build every new or changed document once
python3 wiki.py               # or leave it running: it watches raw/ and builds as files arrive
```

Or double-click `start.bat` (Windows), `start.command` (macOS) or `start.sh` (Linux) to leave it running.

For each document the engine:

1. reads it in order: headings, steps, pictures, tables;
2. leaves out old header lines (Author, Approved by, Version, dates, `=====` lines), and lists each one in the log;
3. builds one page on its template: Summary, then the sections for its type, then References, Related and Sources;
4. checks the page holds everything from the document, in order, before recording it as done.

If a document can't be read completely, it is refused with the reason, and nothing half-built is saved.

## 6. Check the result

| Look at | What it tells you |
|---|---|
| `wiki/index.md` | Every page, grouped by department, then section. |
| `wiki/log.md` | Per document: which labels were guessed, which header lines were left out, anything to check (for example a PDF table). |
| `python3 wiki.py status` | What's still waiting, and files that were skipped, with what to do about them. |
| `python3 wiki.py lint` | A health check: broken links or pictures, pages missing from the index, pages whose document is gone. Saved in `outputs/`. |
| `python3 wiki.py show "raw/Technology/....docx"` | How the engine read one document, block by block. Useful when a page looks wrong. |

Start with about 10 mixed documents, open their pages next to the originals, and compare. Then do the rest.

## 7. Read the wiki

| Where | How | Guide |
|---|---|---|
| Obsidian | Open the `wiki-engine` folder as a vault. | [obsidian.md](obsidian.md) |
| VS Code | Open the folder and preview any page in `wiki/`. | [vscode.md](vscode.md) |
| Notion | `python3 wiki.py export`, then import the zip. | [notion.md](notion.md) |
| SharePoint | Keep the folder in a synced library. `python3 wiki.py export --docx` writes Word copies with pictures to `wiki-docx/`. | [sharepoint.md](sharepoint.md) |

Pictures taken out of documents live in `outputs/assets/`. Keep that folder with the wiki.

## 8. Ask questions

**On your computer:** start Claude Code, Codex, OpenCode or Copilot CLI in the `wiki-engine` folder.

```
> /query How do I reset a password?
```

The agent finds the page through the index, gives every step in order, names the page and department, and saves
the answer in `outputs/`.

**In Teams, Copilot Studio or Foundry:** step-by-step guides with every field to fill in, and the instructions to paste:

- **[Copilot Studio](../copilot-studio/)** (and Teams): knowledge points at the `wiki-docx` folder in SharePoint, or
  `wiki-docx/<Department>` for one department. Run the engine with `WIKI_DOCX=1` so the Word copies stay current.
  A Help Desk Router can send each question to the right department's agent.
- **[Microsoft Foundry](../foundry/)**: upload the pages in `wiki/` (or one department's folder) to File search.
  Don't use Foundry's SharePoint tool for an agent you publish to Teams: Microsoft says it doesn't work there.

## 9. Keep it current

- **To change a page, change its document** and drop the new version into `raw/`. The page is rebuilt. Edits made
  directly to a page are lost on the next rebuild.
- The running engine checks the wiki's health once a week by itself.
- Run it on one computer only. A second copy waits until the first is finished.
- **To start over:** `python3 wiki.py reset` deletes everything built (it asks first) and keeps `raw/` and
  `labels.csv`; then `python3 wiki.py ingest` rebuilds every page.

## 10. Templates for staff writing documents

Staff start every new document from a template in [`source-templates/`](../source-templates/). It sets the
expectation: the right headings, steps in Word's numbering, screenshots under their steps. Documents written on it
become clean pages.

| Template | Use it for | Filled-in example next to it |
|---|---|---|
| `process.dotx` | Anything with steps: how to do something | Connect a laptop to the office printer |
| `system.dotx` | A tool or application: what it is, who uses it, access | Service desk portal |
| `policy.dotx` | Rules people must follow | Password policy |
| `topic.dotx` | Anything else | Your first week |

**Hand them out**

- Put the four `.dotx` files and [`source-templates/README.md`](../source-templates/README.md) (a one-page guide
  for staff) somewhere staff can reach, such as a SharePoint instructions folder.
- Better still, add the templates to the drafts library's **New** menu, so staff always start from a fresh copy.
- Opening a `.dotx` makes a new document, so the template itself never changes.

**How staff fill one in**

1. Title on the first line, then one sentence on what it is and who it's for.
2. Write under each heading. Comments in the margin say what goes there; the wiki never shows them.
3. One action per step, with Word's numbering. Name buttons and menus exactly as they appear on screen.
4. Each screenshot on its own line directly under its step, in line with the text (not floating).
5. Warnings before the step they apply to. End with how to confirm it worked.
6. Fill in or delete every `[bracketed]` line, then save as `.docx` in the department's folder.

A document that still has a `[bracketed]` line is sent back, with the line to fix. The engine recognizes the page
type from the template's headings, so staff never have to label it. Documents you already have don't need
retyping: they ingest as they are, and `labels.csv` fixes any wrong titles or types.

## Commands

| Command | What it does |
|---|---|
| `python3 wiki.py` | Watch `raw/` and build pages as files arrive |
| `python3 wiki.py ingest` | Build everything new or changed, once |
| `python3 wiki.py ingest "raw/Technology/Reset a password.docx"` | Build one document |
| `python3 wiki.py labels` | Write `labels.csv` to check in Excel |
| `python3 wiki.py show "raw/Technology/Reset a password.docx"` | Show how a document was read |
| `python3 wiki.py status` | What's waiting and what was skipped |
| `python3 wiki.py lint` | Health check |
| `python3 wiki.py export` / `export --docx` | Copy for Notion / Word copies for SharePoint and Copilot Studio |
| `python3 wiki.py reset` | Delete everything built, keep `raw/` and `labels.csv` (asks first) |
| `python3 wiki.py doctor` | Check the setup |

On Windows, use `py` instead of `python3`.

## When a document is refused

| Message says | Do this |
|---|---|
| not supported: save it as .docx | Open it in Word and save as `.docx`. |
| a picture of text (scanned) | Run OCR on the PDF, or use the Word original. |
| a picture is linked from outside the document | In Word, insert the picture into the document instead of linking it. |
| reading PDFs needs pdftohtml | Install poppler (see [What you need](#1-what-you-need)). |
| the template prompt [...] is still in the document | Fill in or delete that line in the document. |
| .dotx is not supported | That's the template itself: open it, fill it in, and save the new document as `.docx`. |
| type '...' must be one of | Fix the type in `labels.csv`: process, system, policy or topic. |

[← Back to the README](../README.md)
