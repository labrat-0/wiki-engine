<a href="../README.md"><img src="../.github/guide-copilot-studio.svg" alt="Copilot Studio guide" width="300"></a>

# Wiki Engine as a Copilot agent (Teams and Microsoft 365 Copilot)

**Best for:** giving everyone a **Wiki Engine agent** they can ask in Microsoft Teams, a Teams channel or Microsoft 365 Copilot, answering only from your team's wiki.
The engine keeps the wiki up to date in SharePoint. Copilot Studio turns it into an agent.

## How it fits together

```
raw/  →  Wiki Engine builds wiki/  →  Word copies in wiki-docx/  →  Copilot Studio agent  →  Teams + Microsoft 365 Copilot
                (SharePoint library, synced)                          (knowledge: the wiki-docx folder)
```

> **Why Word copies?** Copilot Studio reads Word, PowerPoint, PDF and Excel files from SharePoint, but not Markdown.
> The engine writes a Word copy of every page to `wiki-docx/` and refreshes it after each ingest.

## What you need

- The wiki running on SharePoint ([SharePoint guide](sharepoint.md))
- Access to [Copilot Studio](https://copilotstudio.microsoft.com) (your admin can tell you which license applies)
- Permission to publish agents to Teams, or an admin who can approve it

## 1. Keep Word copies in SharePoint

On the computer that runs the engine, in the synced `wiki-engine` folder:

```bash
py wiki.py export --docx                 # first time: creates wiki-docx/ (macOS: python3)
```

Then start the engine with Word refresh turned on, so `wiki-docx/` updates after every new document:

```bash
set "WIKI_DOCX=1" && py wiki.py          # Windows Command Prompt
$env:WIKI_DOCX="1"; py wiki.py           # Windows PowerShell
WIKI_DOCX=1 python3 wiki.py              # macOS / Linux
```

## 2. Create the agent

1. Go to **[copilotstudio.microsoft.com](https://copilotstudio.microsoft.com)** → **Create** → **New agent**. Skip the chat and open **Configure**.
2. **Name:** `Wiki Engine` (or *HR Wiki*, *IT Wiki*...). **Description:** *Answers questions from our team wiki, with sources.*
3. **Instructions:** paste the contents of [`agents/wiki-engine-agent-instructions.md`](../agents/wiki-engine-agent-instructions.md).
4. **Knowledge** → **Add knowledge** → **SharePoint** → paste the link to the **`wiki-docx`** folder in your library → **Add**.
5. In the agent's knowledge settings, turn **off** web search and the AI's general knowledge, so it answers only from the wiki.
6. **Create**, then try it in the **Test** pane: *"How do we set up a new hire's laptop?"* It should answer from your pages and name them.

## 3. Publish it to Teams and Microsoft 365 Copilot

1. Click **Publish**.
2. **Channels** → **Teams and Microsoft 365 Copilot** → **Add channel**.
3. Choose who sees it (just you, people you share it with, or everyone in your organization, which needs admin approval).
4. To use it in a Teams **channel**, open the agent in Teams → **Add to a team** → pick the channel. People ask it by @mentioning it.

## Day to day

| Who | What they do |
|---|---|
| Everyone | Ask the agent in Teams or Microsoft 365 Copilot. Add documents to **raw** in SharePoint. |
| Wiki owner | Keeps the engine running with `WIKI_DOCX=1`. New documents reach the agent automatically. |

Answers respect SharePoint permissions: people only get answers from files they're allowed to open.

## Quicker option: Microsoft 365 Copilot agent builder

No Copilot Studio license? In **Microsoft 365 Copilot** → **Create agent**, give it the same name and instructions, and add the `wiki-docx` SharePoint folder as knowledge. It's simpler, but has fewer publishing options.

## Make it yours

- **One agent per department:** each department's `wiki-engine` folder gets its own agent, for example *HR Wiki* or *IT Wiki*.
- **Change how it answers:** edit the instructions (tone, length, language).
- **Already built a Foundry agent?** Add it to Copilot Studio as a connected agent instead ([Foundry guide](foundry.md)).

## Troubleshooting

| Problem | Fix |
|---|---|
| "I couldn't find information" | Point knowledge at `wiki-docx` (Word), not `wiki` (Markdown). Indexing new files can take a while. |
| Old answers | Is the engine running with `WIKI_DOCX=1`? Check that the `.docx` dates in `wiki-docx` are recent. |
| Agent not visible in Teams | Organization-wide publishing waits for admin approval in the Microsoft 365 admin center. |

[← Back to the README](../README.md)
