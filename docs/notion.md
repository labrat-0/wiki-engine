<a href="../README.md"><img src="../.github/guide-notion.svg" alt="Notion guide" width="300"></a>

# Wiki Engine in Notion

**Best for:** sharing the wiki with people who already live in Notion, with comments, sharing permissions and Notion AI on top.
The wiki is built in the `wiki-engine` folder, then imported into Notion as pages.

## What you need

- A Notion workspace
- The `wiki-engine` folder ([download](../README.md#get-started-in-5-minutes)) with pages built by `python3 wiki.py`
- Python 3.8+ (for the export command)

## Set it up

1. Build the wiki: drop files into `raw/` and run the engine (`python3 wiki.py`, or double-click `start.bat` / `start.command` / `start.sh`).
2. Export a Notion-ready copy. In a terminal **in the `wiki-engine` folder**:
   ```bash
   python3 wiki.py export
   ```
   This creates `export/wiki-<date>.zip`: every page, with `[[links]]` turned into normal links and every image included.
3. In Notion, create an empty page to hold the wiki (for example **Team Wiki**) and open it.
4. Open **Import** (in the sidebar, or under **Settings**) → **Text & Markdown** → choose the zip.
5. Start from the imported **index** page.

## Day to day

| To do this | Do this |
|---|---|
| Add knowledge | Drop files into `raw/` in the `wiki-engine` folder. The engine updates the wiki. |
| Update Notion | Run `python3 wiki.py export` again and import the new zip into the same parent page. Archive the previous import. |
| Share | Use Notion's normal sharing on the parent page. |
| Ask questions | Use Notion AI on the imported pages, or ask your agent in the `wiki-engine` folder (answers cite sources and save to `outputs/`). |

> **Keep the folder as the source of truth.** Edits made in Notion don't flow back. If someone improves a page in Notion, copy the change into the matching file in `wiki/` (or drop a note in `raw/`) so the next export keeps it.

## Make it yours

- **Export on a schedule:** run `python3 wiki.py export` from cron or Task Scheduler (weekly is plenty), then import when it suits you.
- **Change page style** (headings, summaries, length): edit `AGENTS.md`.
- **Several teams:** one `wiki-engine` folder and one Notion parent page per team.

## Troubleshooting

| Problem | Fix |
|---|---|
| Images missing in Notion | Import the **zip**, not single `.md` files. |
| Links between pages broken | Import everything from one zip in one go, so Notion can match the pages. |
| `export/` folder is empty | The wiki has no pages yet. Drop a file in `raw/` and let the engine run first. |

[← Back to the README](../README.md)
