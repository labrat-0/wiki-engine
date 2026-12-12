<a href="../README.md"><img src="../.github/guide-vscode.svg" alt="VS Code guide" width="300"></a>

# Wiki Engine in VS Code

**Best for:** doing everything in one window: drop files, run the engine, read formatted pages, and ask GitHub Copilot (or Claude Code or Codex) questions about the wiki.

## What you need

- [Visual Studio Code](https://code.visualstudio.com)
- **GitHub Copilot** (Chat) signed in, and/or the Claude Code or Codex extension
- Python 3.8+

## Set it up

1. **File → Open Folder…** → choose the **`wiki-engine`** folder. Opening this exact folder is what lets Copilot see `AGENTS.md` and the commands.
2. **Terminal → New Terminal.** It opens in the right folder automatically. Run:
   ```bash
   python3 wiki.py doctor     # Windows: py wiki.py doctor
   python3 wiki.py            # starts the engine; leave this terminal open
   ```
3. Open **Copilot Chat** (the chat icon) and switch the mode to **Agent**.
   Copilot automatically follows `.github/copilot-instructions.md`, which points it to `AGENTS.md`.

## Day to day

| To do this | Do this |
|---|---|
| Add knowledge | Drag approved files into `raw/<Department>/` in the Explorer sidebar. |
| Read a page | Open any file in `wiki/` and press **Ctrl/Cmd + Shift + V** for the formatted preview with images. |
| Ingest one file now | In Copilot Chat type `/ingest` and give the file, e.g. `raw/Technology/onboarding.docx`. |
| Ask a question | `/query How do we set up a new hire's laptop?` |
| Health check | `/lint` |
| Notion copy | `/export` |

The `/` commands come from the prompt files in `.github/prompts/`. With the Claude Code extension, the same commands come from `.claude/commands/`. With Codex, just ask in words ("Ingest raw/onboarding.docx following AGENTS.md").

## Make it yours

- **Change the rules:** edit `AGENTS.md`, and Copilot, Claude and Codex all pick it up.
- **Add your own command:** copy any file in `.github/prompts/`, rename it, change the text. It shows up as a new `/` command.
- **Turn on Obsidian-style links:** a wikilinks extension (for example Foam) makes `[[links]]` clickable in the editor.

## Troubleshooting

| Problem | Fix |
|---|---|
| `/ingest` doesn't appear | Make sure you opened the `wiki-engine` folder itself, and that Chat is in **Agent** mode. |
| Copilot ignores the rules | Check that `.github/copilot-instructions.md` exists, and ask it to "read AGENTS.md first". |
| `python3` not found (Windows) | Use `py` instead, or install Python from python.org. |

[← Back to the README](../README.md)
