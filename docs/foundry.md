<a href="../README.md"><img src="../.github/guide-foundry.svg" alt="Microsoft Foundry guide" width="300"></a>

# Wiki Engine with Microsoft Foundry

**Best for:** organizations on Azure that want their own models, a governed **Wiki Engine agent** with evaluations, and one-click publishing to Teams and Microsoft 365 Copilot.

There are two ways to use Foundry, and you can do both:

| | What Foundry does | You get |
|---|---|---|
| **A. Build the wiki** | Your Foundry model deployment writes the wiki pages | Ingest runs on your Azure tenant's models |
| **B. Answer from the wiki** | A Foundry agent searches the wiki and answers | An agent you can test, evaluate and publish to Teams |

## What you need

- A [Microsoft Foundry](https://ai.azure.com) project with a chat model deployed
- The `wiki-engine` folder with some pages in `wiki/` ([get started](../README.md#get-started-in-5-minutes))

## A. Build the wiki with Foundry models

The engine calls an agent CLI, and the agent calls your Foundry deployment. [OpenCode](opencode.md) is the easiest bridge:

1. In OpenCode, run `/connect` → **Azure**, and enter your resource name and API key from the Foundry project.
2. Run `/models` and pick your deployment.
3. Start the engine with OpenCode:
   ```bash
   WIKI_AGENT=opencode python3 wiki.py      # Windows PowerShell: $env:WIKI_AGENT="opencode"; py wiki.py
   ```

Every document dropped into `raw/` is now processed by your Foundry model.

## B. Create the Wiki Engine agent

1. Open **[ai.azure.com](https://ai.azure.com)** → your project → **Agents** → **New agent**.
2. **Name:** `Wiki Engine`. **Model:** your deployment.
3. **Instructions:** paste [`agents/wiki-engine-agent-instructions.md`](../agents/wiki-engine-agent-instructions.md).
4. **Knowledge / tools** → **File search** → upload every file in **`wiki/`**. Foundry's file search reads Markdown directly, up to 10,000 files per store.
5. Try it in the **playground**: *"How do we set up a new hire's laptop?"* It should answer from your pages and name them.

**Wiki on SharePoint?** Instead of uploading files, add the **SharePoint** tool and point it at the `wiki-docx` folder (keep the engine running with `WIKI_DOCX=1`). The agent then always sees the latest pages.

## Test it before people use it

Foundry evaluations tell you whether the agent's answers are grounded in the wiki:

1. Collect real questions. The answers your team saved in `outputs/` are a ready-made test set.
2. In the project, open **Evaluation** and run the agent over those questions with groundedness and relevance evaluators.
3. Fix gaps by adding documents to `raw/`, not by changing the instructions. Re-run after each change.

## Publish to Teams and Microsoft 365 Copilot

1. In the agent, click **Publish** → **Teams and Microsoft 365 Copilot**.
2. Choose **Just you** (available right away) or **People in your organization** (a Microsoft 365 admin approves it, then it shows under *Built by your org*).
3. In Teams, add it to a channel so the whole team can @mention it.

Need more control? You can also download the app package and upload it in Teams yourself, or add the Foundry agent to Copilot Studio as a connected agent ([Copilot Studio guide](copilot-studio.md)).

## Keep the agent current

| Your setup | How the agent gets new pages |
|---|---|
| File search (uploaded pages) | After new ingests, upload the changed pages again. `wiki/log.md` lists what changed and when. |
| SharePoint tool on `wiki-docx` | Automatic while the engine runs with `WIKI_DOCX=1`. |

## Make it yours

- **One agent per department**, each with its own `wiki-engine` folder and instructions.
- **Governance:** content stays in your tenant; access follows your Azure and Microsoft 365 permissions.
- **Change answer style** in the instructions; change page style in `AGENTS.md` and `templates/`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Agent answers from general knowledge | Tighten the instructions ("answer only from the wiki") and check that file search is attached. |
| New pages not found | Re-upload changed pages, or use the SharePoint tool on `wiki-docx`. |
| Not visible in Teams | Organization-wide publishing waits for admin approval. |

[← Back to the README](../README.md)
