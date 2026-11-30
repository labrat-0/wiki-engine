<a href="../README.md"><img src="../.github/guide-sharepoint.svg" alt="SharePoint guide" width="300"></a>

# Wiki Engine on SharePoint

**Best for:** a department wiki everyone can feed from SharePoint, Teams or File Explorer, inside your Microsoft 365 tenant.
The folder lives in a SharePoint document library. One computer runs the engine; everyone else just adds files and reads.

## What you need

- A SharePoint site where your team can edit a document library
- OneDrive sync on the computer that will run the engine
- Python 3.8+ and one AI agent your organization allows (Claude Code, Codex, OpenCode, Copilot CLI) on that computer

## Set it up (once, by the wiki owner)

1. Upload the whole `wiki-engine` folder to the document library (for example **Documents → Team Wiki**).
2. In the library, click **Sync** so OneDrive brings the folder to your computer.
3. Open a terminal **in the synced `wiki-engine` folder**:
   - Windows: open the folder in File Explorer → right-click an empty spot → **Open in Terminal**
   - macOS: right-click the folder in Finder → **New Terminal at Folder**
4. Check it, then start it:
   ```bash
   py wiki.py doctor     # macOS/Linux: python3 wiki.py doctor
   py wiki.py            # or double-click start.bat
   ```
   Leave it running (or run it on an always-on machine). The engine waits until each file has fully synced before reading it.

## Day to day (everyone)

| To do this | Do this |
|---|---|
| Add knowledge | Upload or drag files into **raw** in SharePoint, Teams (Files tab) or the synced folder. Pictures go in **raw/assets**. |
| Read the wiki | Open the **wiki** folder: start at `index.md`. SharePoint shows Markdown as text; for formatted pages with images, open the synced folder in [Obsidian](obsidian.md) or [VS Code](vscode.md). |
| Ask questions | Ask the wiki owner's agent, or use your own agent on the synced folder. Answers are saved in **outputs** for everyone. |
| Share with Notion users | `py wiki.py export`, then follow the [Notion guide](notion.md). |

## Make it yours

- **One wiki per department:** one `wiki-engine` folder per team library. Each has its own rules in `AGENTS.md`.
- **Permissions:** use SharePoint permissions as usual. For example, everyone can add to `raw`, only the owner edits `wiki` and `AGENTS.md`.
- **Approved AI only:** set `WIKI_AGENT` to the agent your organization approves, or `WIKI_AGENT_CMD` for an internal tool.
- **Run it as a service:** start `start.bat` from Windows Task Scheduler at logon so it survives restarts.

## Troubleshooting

| Problem | Fix |
|---|---|
| Files never get processed | Is the engine running on the synced computer? Is the library set to **Always keep on this device**? |
| A file is processed twice | It changed. The engine re-reads changed files and updates the existing pages instead of duplicating them. |
| Two computers both run it | Run the engine on one computer only. A lock file stops a second watcher on the same machine. |

[← Back to the README](../README.md)
