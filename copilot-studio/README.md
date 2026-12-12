<a href="../README.md"><img src="../.github/guide-copilot-studio.svg" alt="Copilot Studio guide" width="300"></a>

# Wiki Engine with Copilot Studio: department agents and a routing agent, step by step

**Best for:** low-code agents in Teams and Microsoft 365 Copilot: one per department, plus a **Help Desk Router**
that sends each question to the right department.

**How the pieces fit:**

```
Your computer                             SharePoint                     Copilot Studio (low code)
raw/Technology/ --python3 wiki.py--> wiki-docx/Technology/ ---> Technology Wiki agent ---+
raw/HR/         --python3 wiki.py--> wiki-docx/HR/         ---> HR Wiki agent         ---+--> Help Desk Router --> Teams
                                                                      (Department directory in its instructions)
```

The engine runs on a computer that syncs the SharePoint library; Copilot Studio never runs it. It writes Word
copies of the pages to `wiki-docx/`, one folder per department, and the agents read those.

Checked against Microsoft Learn on 2026-12-12 (standard Copilot Studio experience). If your screen has the newer
"Microsoft Copilot" experience, the same settings exist under similar names.

---

## 1. The building blocks, and what each is for here

| Part | Use it? | What for |
|---|---|---|
| **Instructions** | **Yes** | The rules: answer only from the wiki, every step in order. Up to 8,000 characters. |
| **Knowledge** | **Yes** | The department's wiki pages. See step 3 for SharePoint or uploaded files. |
| **Agents** | **Yes, in the router** | The department agents, connected to the router so it can hand questions over. |
| **Topics** | **A few** | Fixed conversations: the greeting, "the wiki doesn't cover that", "suggest a document". |
| **Tools** (Power Automate flows) | **Optional** | Actions: send a request for a missing document to your drafts folder, or raise a ticket. |
| **General knowledge, Web Search** | **No: turn off** | They answer from outside the wiki. |

---

## Who can see what

Wiki owners set up the agents; everyone else only asks questions. With SharePoint knowledge, each person's answers
come only from pages they can open: give each department **Read** on its own `wiki-docx/<Department>` folder, and
people outside it get nothing from those pages, even through the router. Uploaded files don't do this: everyone who
can use the agent can get answers from every uploaded file.

---

## 2. Before you start

1. On the computer that syncs the SharePoint library, keep the engine running with Word copies turned on:

   ```bash
   WIKI_DOCX=1 python3 wiki.py          # Windows PowerShell: $env:WIKI_DOCX="1"; py wiki.py
   ```

   `wiki-docx/` then mirrors the departments: `wiki-docx/Technology/`, `wiki-docx/HR/` ...
2. You need a Copilot Studio license that can publish (a trial can't), and everyone using the agents needs at least
   **Read** permission on the department's `wiki-docx` folder.

---

## 3. Choose how each agent gets its pages

| | **SharePoint knowledge** (recommended) | **Uploaded files** |
|---|---|---|
| Stays current | Yes: it reads the folder | No: re-upload after changes |
| Respects SharePoint permissions | Yes | No: everyone who can use the agent sees every file |
| Works in Teams **channels and group chats** | **No: 1:1 chats only** | Yes |
| Limits | Searches the folder and its subfolders | Up to 500 files, 512 MB each |

Microsoft states that in group chats and channels, agents "can't use knowledge sources that require end-user
authentication, such as SharePoint". So use SharePoint for agents people chat with one to one, or in Microsoft 365
Copilot, and uploaded files only for an agent that must answer in a channel.

**Pictures:** Copilot Studio doesn't read pictures in Word files, so agents answer in text. The instructions tell
them to write "(screenshot in the wiki page)" at those steps; people open the page for the picture.

---

## 4. Create a department agent

Repeat for each department.

1. In [Copilot Studio](https://copilotstudio.microsoft.com), create a blank agent (**Agents** → **Create blank agent**).
2. On **Overview**, edit the details:

   | Field | Value |
   |---|---|
   | **Name** (up to 42 characters) | `Technology Wiki` |
   | **Description** (up to 1,024) | `Answers Technology how-to questions from the Technology wiki: email, accounts, printers, laptops. Gives every step in order and names the page used.` Name what the department covers: the router uses this description to choose the agent. |
   | **Instructions** | The whole of [`instructions.md`](instructions.md) in this folder, with every `[Department]` replaced by `Technology`. |

3. **Knowledge** → **Add knowledge** → **SharePoint** (or upload, per step 3):

   | Field | Value |
   |---|---|
   | **URL** | The department's Word copies: `https://[company].sharepoint.com/sites/[site]/Shared%20Documents/[folder]/wiki-docx/Technology` |
   | **Name** | `Technology wiki pages` |
   | **Description** | `The Technology department's approved procedures, systems and policies. Use it for every Technology question.` |

   Then **Add to agent**. Only that folder and its subfolders are searched, so each agent sees only its department.
   Avoid `&` in file and folder names.
4. **Settings** → **Generative AI**:
   - **Use generative AI orchestration:** **Yes** (the default for new agents; the router needs it).
   - **Use general knowledge:** **Off**.
   - **Allow ungrounded responses:** **Off**, so when the wiki has no answer, the Fallback topic runs (step 7).
   - **Use information from the Web** / **Web Search:** **Off**.
   - **Let other agents connect to and use this one:** **On** (the default), so the router can use it.
5. **Security** → **Authentication:** keep **Authenticate with Microsoft** (the default). Without it, SharePoint
   knowledge returns nothing.
6. **Test**, then **Publish**. The router can only use a department agent's **published** version.

---

## 5. Create the Help Desk Router

1. Create another blank agent:

   | Field | Value |
   |---|---|
   | **Name** | `Help Desk Router` |
   | **Description** | `Finds the right department for any question and passes it to that department's wiki agent.` |
   | **Instructions** | The whole of [`router-instructions.md`](router-instructions.md) in this folder |

2. **Fill in the Department directory** at the end of the router instructions before pasting them: one row per
   department, with what it handles, what it doesn't, its agent's name and its contact. Replace every `[...]`
   example and delete the comment above the table. You can leave it as examples for a first test, then fill it in.

   Make the "Handles" column specific: it's what routing is decided on. Optionally add `wiki-docx/index.docx` as the
   router's knowledge: the engine writes it, listing every page by department, so the router knows what each wiki covers.

3. **Agents** → **Add an agent** → pick each department agent, and check its description. Descriptions that
   overlap make routing unreliable, so make each one name its own subjects.
4. **Settings:** the same as step 4.4, with generative orchestration on.
5. **Test** questions for each department, one that fits two departments (it should ask which), and one that fits
   none. Then **Publish**.

**Connected or child agents?** These steps use **connected agents**: separate agents each department can own,
publish and update on its own. Child agents live inside one agent and suit a single owner with a few subjects.
Microsoft's rule of thumb: past 30 to 40 choices (agents, topics and tools together), an agent picks less reliably,
which is another reason for separate department agents.

Connected agents must be in the **same environment** as the router and **published**, and you must own them or have
them shared with you. Foundry agents can also be connected (in preview), so a department built in Foundry
([Foundry guide](../foundry/README.md)) can sit behind the same router.

---

## 6. Topics worth adding

With generative orchestration, a topic's trigger is **The agent chooses**: it runs when its name and description
match the question, so write the description as what the person wants.

| Topic | Where | Trigger description | What it does |
|---|---|---|---|
| **Conversation Start** (system topic) | Every agent | Runs on first contact | Greets, says what the agent covers: "I answer Technology questions from the Technology wiki." In Teams it runs once. |
| **Fallback** (system topic) | Department agents | Runs when the wiki has no answer | "The Technology wiki doesn't cover that yet." Then offers to suggest a document (below) or go to the router. |
| **Suggest a document** | Department agents | "The person wants to request or suggest new documentation" | Asks what's missing, then calls the flow in step 7. |
| **Escalate** (system topic) | Router | "talk to a person" | Gives the department's contact from the directory, or your escalation route. |

Keep topics few. Answers come from the wiki, not from topics.

---

## 7. A Power Automate flow as a tool (optional)

Example: **Suggest a wiki document** saves the request into your SharePoint **drafts** folder, so it enters your
review → intake → raw process like any other document.

1. Create the flow with the **When an agent calls the flow** trigger, inputs `Department` and `What is missing`.
2. Add **Create file** (SharePoint) into `drafts/<Department>/`, then **Respond to the agent** with a short message
   such as "Thanks, the Technology team will review it." In its settings, **Asynchronous response** must be **Off**.
3. Publish the flow. It must answer within 100 seconds.
4. In the agent: **Tools** → **Add a tool** → **Flow** → pick it → **Add and configure**, give it a clear description
   ("Records a request for missing documentation"), **Save**. Or call it from the Suggest a document topic with
   **Add node** → **Add a tool**, so only that topic uses it.

---

## 8. Test before people use it

1. In the **Test your agent** pane, ask a how-to from a page: every step, in order, the source, and the department.
   **Check the citations:** the answer ends with "Source:" and the page title, and Copilot's numbered references
   link to that page's Word copy. Ask a department question through the **router** too, and check the citations
   are still there after the handoff.
2. Use **Evaluation** → **New evaluation** → **Single responses** with a test set of up to 100 questions. Import a CSV
   with the columns `Question` and `Expected response`; for a how-to, the expected response is the page's steps.
   Useful test methods: **Meaning match** and **Keyword match** (for exact button names). Results stay for 89 days.
3. Re-run the same test set after changing instructions, knowledge or the model.
4. For the router: one question per department, plus ambiguous and out-of-scope questions.

Fix a wrong answer by improving the **document** and rebuilding, not by adding rules to the instructions.

---

## 9. Publish to Teams and Microsoft 365 Copilot

1. **Publish** → **Publish**.
2. **Channels** → **Microsoft 365 and Microsoft Teams** → turn on **Make agent available in Microsoft Copilot** if
   wanted → **Add channel**.
3. **See agent in Teams** installs it for you to try.
4. **Availability options:** **Copy link**, **Show to my teammates and shared users**, or **Show to everyone in my
   org** → **Submit to org catalog** (a Teams admin approves it; it then appears under Built for your org).

Publish the department agents first, then the router. People can usually use just the router.
A newly published version takes effect in a new conversation; typing "start over" forces it.

---

## 10. Keep it current

- **SharePoint knowledge:** nothing to do. The engine updates `wiki-docx/` when documents change, and the agents read it.
- **Uploaded files:** delete the old file, then upload the new one. `wiki/log.md` lists what changed.
- **A new department:** create its agent (step 4), add its row to the Department directory in the router's
  instructions, connect it to the router, republish the router.
- **Changed instructions or settings:** test (step 8), then publish again.

---

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| "No response", or nothing found | The person lacks Read permission on the folder, or authentication isn't **Authenticate with Microsoft**. |
| Works in a 1:1 chat, not in a channel | SharePoint knowledge doesn't work in channels or group chats. Use uploaded files for that agent, or chat 1:1. |
| Answers from general knowledge | **Use general knowledge** and **Web Search** must be off, and the instructions pasted whole. |
| Router picks the wrong department | Make the department agents' descriptions and the "Handles" column of the directory in the router's instructions more specific; remove overlaps. |
| Router doesn't see a department agent | It must be published, in the same environment, and allow connections from other agents. |
| Old answers | Start a new conversation ("start over"). With uploaded files, re-upload the changed page. |
| Steps missing from a long procedure | Ask for every step to confirm the page has them; split very long documents into one task each. |

[← Back to the README](../README.md)
