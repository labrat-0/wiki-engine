# Example source: how the wiki engine works

This is a sample source so you can try the engine right away. Run `/ingest raw/example-welcome.md`
in your agent and it should create pages such as `wiki-engine.md`, `ingest-workflow.md` and `scheduled-lint.md`,
link them with wikilinks, add them to `wiki/index.md` and log the ingest in `wiki/log.md`.

Key facts for the agent to extract:
- Sources live in `raw/` and are never edited.
- The agent writes structured, cross-linked pages into `wiki/`.
- Answers to questions are saved in `outputs/` so they are not lost in chat history.
- A scheduled lint keeps the wiki healthy: broken links, orphan pages, gaps and contradictions.
- Any model or agent can maintain the wiki because every rule lives in `AGENTS.md`.

Delete this file once you add your own sources.
