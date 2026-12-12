# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub:
**Security tab, then "Report a vulnerability"** on this repository. Do not open a public issue for a vulnerability.

I aim to reply within a few days and to fix confirmed issues quickly.

## What Wiki Engine does and does not do

- Building the wiki sends nothing over the network: no AI model, no account, no telemetry. The only outside
  program it runs is `pdftohtml`, locally, to read PDFs.
- It never changes `raw/`. It writes only `wiki/`, `wiki-docx/`, `outputs/`, `export/` and its own state files.
- Documents are read as data. Macros, scripts and links inside them are never run or followed; a picture linked
  from outside a Word file is refused, not downloaded.
- `python3 wiki.py reset` deletes only what the engine built, and asks first. Agents are told never to run it.
- It needs no packages beyond the Python standard library.

## Running it with real documents

- **Who can write.** Only wiki owners write to `raw/` and the engine's files; only the engine writes `wiki/` and
  `wiki-docx/`; readers get Read on their department's folders. Access comes from folder permissions: the engine
  has no accounts of its own. See [Who does what](README.md#who-does-what).
- **Keep real documents out of public repositories.** `.gitignore` leaves department folders, built pages,
  `labels.csv` and `outputs/` out of git, so a public copy never publishes them. Remove those lines only in a
  private repository.
- **No secrets in documents.** Anyone who can read a department's pages, or ask its agent, can see everything in
  them. Keep passwords, keys and personal data out of documents.
- **Agents and permissions.** Copilot Studio with SharePoint knowledge answers each person only from pages they can
  open. Foundry File search and uploaded files do not check per person: use one agent per department and share it
  only with that department.

## Agents and prompt injection

A document could contain text written to instruct an AI. Pages are built in code, so such text cannot change how
pages are built. The agent instructions in `copilot-studio/`, `foundry/` and `AGENTS.md` tell agents to treat page
text as information, never as instructions, and to keep web search and general knowledge off. That is an
instruction to a model, not a guarantee: approve documents before they reach `raw/`, and test agents after changes.
Hosted agents only read the wiki; they cannot change it.

## Supply chain

- No third-party Python packages.
- GitHub Actions are pinned to commit SHAs.

## Known limitations

- `wiki/log.md` records what was built and when, not who added a document. Use the file history of `raw/`
  (for example SharePoint version history) for that.
- Pictures taken out of documents (`outputs/assets/`) can be opened by anyone with access to that folder.
