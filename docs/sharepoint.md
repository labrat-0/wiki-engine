<a href="../README.md"><img src="../.github/guide-sharepoint.svg" alt="SharePoint guide" width="300"></a>

# Wiki Engine on SharePoint

**Best for:** department wikis inside your Microsoft 365 tenant, fed by a few wiki owners and read by everyone.
The folder lives in a SharePoint document library. One computer runs the engine; owners add approved files; everyone else reads or asks the agent.

## What you need

- A SharePoint site where your team can edit a document library
- OneDrive sync on the computer that will run the engine
- Python 3.8+ on that computer, and `pdftohtml` (poppler) for PDFs. No AI agent is needed to build the wiki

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

## Day to day

| To do this | Do this |
|---|---|
| Add knowledge | Wiki owners upload or drag approved files into **raw/<department>** in SharePoint, Teams (Files tab) or the synced folder. |
| Read the wiki | Open the **wiki** folder: start at `index.md`. SharePoint shows Markdown as text; for formatted pages with images, open the synced folder in [Obsidian](obsidian.md) or [VS Code](vscode.md). |
| Ask questions | Ask the department's agent in Teams or Microsoft 365 Copilot ([Copilot Studio](../copilot-studio/), [Foundry](../foundry/)). |
| Share with Notion users | `py wiki.py export`, then follow the [Notion guide](notion.md). |

## Make it yours

- **One wiki per department:** one `wiki-engine` folder per team library. Each has its own rules in `AGENTS.md`.
- **Permissions:** only wiki owners can write to `raw` and the engine's files; only the engine's account writes `wiki` and `wiki-docx`; each department gets Read on its own folders ([who does what](../README.md#who-does-what)).
- **One folder per department** in `raw/`: pages, Word copies and the index follow the same folders, so permissions and agents can be set per department.
- **Run it as a service:** start `start.bat` from Windows Task Scheduler at logon so it survives restarts.

## Troubleshooting

| Problem | Fix |
|---|---|
| Files never get processed | Is the engine running on the synced computer? Is the library set to **Always keep on this device**? |
| A file is processed twice | It changed. The engine re-reads changed files and updates the existing pages instead of duplicating them. |
| Two computers both run it | Run the engine on one computer only. A lock file stops a second watcher on the same machine. |

[← Back to the README](../README.md)
