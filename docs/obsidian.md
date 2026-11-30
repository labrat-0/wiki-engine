<a href="../README.md"><img src="../.github/guide-obsidian.svg" alt="Obsidian guide" width="300"></a>

# Wiki Engine in Obsidian

**Best for:** reading and browsing the wiki with clickable links, backlinks, images inline and a graph of how everything connects.
Obsidian is the reader. The engine (or your agent) does the writing.

## What you need

- [Obsidian](https://obsidian.md) (free, Windows, macOS, Linux)
- The `wiki-engine` folder ([download](../README.md#get-started-in-5-minutes))
- One AI agent for building the wiki (Claude Code, Codex, OpenCode, Copilot CLI)

## Set it up

1. Open Obsidian → **Open folder as vault** → pick the **`wiki-engine`** folder itself (not `wiki/`), so links to images in `raw/assets/` work.
2. **Settings → Files and links**
   - **Use [[Wikilinks]]**: on
   - **Default location for new attachments**: *In the folder specified below* → `raw/assets`
3. Start the engine so new files get processed:
   - double-click `start.bat` (Windows), `start.command` (macOS) or `start.sh` (Linux), **or**
   - open a terminal in the `wiki-engine` folder and run `python3 wiki.py`

## Day to day

| To do this | Do this |
|---|---|
| Add knowledge | Copy files into `raw/` with your normal file manager. Images go in `raw/assets/`. |
| Start browsing | Open `wiki/index.md`: one line per page |
| See connections | Press **Ctrl/Cmd + G** (graph view), or open **Backlinks** in the right sidebar |
| Find anything | **Ctrl/Cmd + Shift + F** searches every page |
| Read a saved answer | Open `outputs/` |

New pages appear in Obsidian on their own within a minute or so of dropping a file in.

## Ask questions

Obsidian doesn't run the agent. Open your agent in a terminal **in the `wiki-engine` folder** and ask (see the [Claude Code](claude-code.md), [Codex](codex.md), [OpenCode](opencode.md) or [Copilot CLI](copilot-cli.md) guide). Answers land in `outputs/` and show up in Obsidian right away.

## Make it yours

- **Hide the plumbing:** Settings → Files and links → **Excluded files** → add `outputs/` and `raw/` if you only want to see the wiki.
- **Change how pages are written** (tone, length, sections, language): edit `AGENTS.md`. Every agent follows it.
- **One vault per team:** make a copy of the whole `wiki-engine` folder per team and open each as its own vault.

## Troubleshooting

| Problem | Fix |
|---|---|
| Images don't show | The vault must be the `wiki-engine` folder, not `wiki/`. |
| Links show as plain text | Turn on **Use [[Wikilinks]]** (step 2). |
| No new pages appear | Is the engine running? Run `python3 wiki.py status` in the `wiki-engine` folder. |

[← Back to the README](../README.md)
