# Wiki Maintenance Schema

This schema defines how any agent (human, LLM, or hybrid workflow) should build and maintain a persistent knowledge base from raw source documents in `raw/`, readable by people in Obsidian, Notion, SharePoint or GitHub, and queryable by any agent.

## Directory Structure (3-Folder Architecture)
- `raw/`: Source of truth, append-only. Never modify files here. All source .md files + assets (images, videos, scripts) live here.
- `wiki/`: Agent-authored structured pages. Cross-linked markdown files viewed in Obsidian.
- `outputs/`: Persistent query responses, reports, analysis. Not lost in chat history.
- `templates/`: The page templates every wiki page must follow (see Page Templates).
- `agents/`: Instructions for a Wiki Engine agent in Copilot Studio or Microsoft Foundry (answers from the wiki).
- `wiki-docx/`: Word copies of the wiki pages, written by `scripts/docx_export.py`. Generated: never edit them by hand.

## Two Ways to Use It
The same files serve two audiences, so write for both:
- **People** read and browse `wiki/` in Obsidian (graph view, backlinks), Notion (import via `scripts/export.py`), SharePoint or GitHub. Pages must read well on their own: a summary first, clear headings, images shown inline.
- **Agents** query the wiki through `wiki/index.md`, answer with citations, and save answers to `outputs/`. Keep the index accurate and one line per page so any agent can find the right pages fast.

## Images and Assets
- Images, videos, PDFs and scripts live in `raw/assets/` (or next to their source in `raw/`). Never move or rename them.
- In wiki pages, prefer standard Markdown image links, e.g. `![Network diagram](../raw/assets/network-diagram.png)`. They render in Obsidian, GitHub, SharePoint previews and VS Code, and `scripts/export.py` carries them into Notion.
- `![[file.png]]` embeds are fine for Obsidian-only use; the export script converts them.
- Every image gets descriptive alt text so agents (and screen readers) know what it shows.

## Mandatory Asset Preservation (No Lost Images/Videos)
When ingesting any source file:
1. Scan for all asset references (png, jpg, mp4, ps1, pdf, etc.)
2. Preserve 100% of asset links in generated wiki/output pages
3. Use Obsidian-compatible relative paths to raw/ assets: e.g., `![Azure Arch](../raw/azure-arch.png)` (from a page directly in `wiki/`) or `![[azure-arch.png]]` if asset is in same folder
4. Never omit asset references, even if the asset cannot be immediately processed
5. Verify all asset links are valid before finishing ingest

## Ingest (Compilation) Workflow
1. Read this schema (AGENTS.md) first
2. Read the entire source completely and identify key takeaways. Sources can be Markdown, text, PDF, Word, PowerPoint, Excel, HTML, CSV or JSON. When `wiki.py` has extracted the text to `.wiki-cache/extracted/`, read that file but cite the original in `raw/`
3. Extract key information: entities, concepts, facts, claims, and relationships
4. Create or update markdown files in `wiki/`:
   - Pick the page type and copy its template from `templates/` (see Page Templates). Rewrite the source into that structure; never paste a source in as-is
   - Use lowercase, hyphenated filenames (e.g., `machine-learning.md`, `azure-arc.md`)
   - Fill in the template's YAML frontmatter: `title`, `type`, `tags`, `sources`, `date_ingested`, `updated`
   - Start with the Summary section
   - Include [[wikilinks]] to related pages (Obsidian-compatible)
5. Update existing pages when new information relates:
   - Merge new information into existing pages
   - Note contradictions or updates from newer sources
   - Add cross-references to related pages
   - NEVER overwrite entire files — update only relevant sections
   - Keep the page on its template: add new facts to the matching section, add the source to `sources` and the Sources section, and set `updated` to today
6. Update `wiki/index.md` with new entries (1 line per page: `[Title](filename.md) - summary`)
7. Append to `wiki/log.md`: `## [YYYY-MM-DD] ingest | Source Name`

## Page Templates
Every page in `wiki/` (except `index.md` and `log.md`) follows one template from `templates/`, so the wiki reads the same whichever agent or model wrote it.

| Type | Template | Use it for |
|---|---|---|
| `topic` | `templates/topic.md` | The default: concepts, projects, teams, overviews |
| `process` | `templates/process.md` | How-tos, procedures, checklists: anything with steps |
| `system` | `templates/system.md` | A system, tool or application |
| `policy` | `templates/policy.md` | Rules people must follow |

Rules:
1. Choose the type that fits best. If a source covers several things, split it into several pages (for example one `process` page and one `system` page) and link them.
2. Keep the template's headings word for word and in the same order. Every heading marked `<!-- required -->` must be on the page. Leave out optional sections that would be empty.
3. Do not copy the `<!-- required -->` markers or the placeholder text into real pages.
4. Write in plain, short sentences. Use the source's facts, not its formatting: no pasted tables of contents, headers, footers or slide numbers.
5. `sources` in the frontmatter and the Sources section list every `raw/` file the page draws on.
6. If the templates folder has other templates (a team may add its own), they follow the same rules. Use the `type` that matches the template's filename.
7. `scripts/wikilint.py` checks every page against its template: frontmatter keys, a known `type`, and the required sections.

## Wikilink Formatting (Obsidian-Compatible)
- Use `[[page-name]]` syntax for internal links
- Links should be lowercase, hyphenated
- Example: `See [[machine-learning]] for more details.`
- Avoid duplication: link to existing pages instead of recreating content

## Avoiding Duplication
- Search existing wiki before creating new pages
- Merge similar topics into existing pages when appropriate
- Use "See also" sections to link related pages
- If a concept spans multiple pages, create one canonical page and link to it

## Prefer Merging Knowledge
- Synthesize information from multiple sources
- When sources contradict, note both positions with sources cited
- Build synthesis pages that combine entity + concept knowledge
- Keep the wiki compounding — each ingest makes it richer

## Lint Workflow (Periodic, run after 5-10 ingests)
The agent should systematically review the wiki to maintain quality and coherence:
1. Read all wiki pages
2. Check for contradictions, stale claims, missing cross-links, and pages that drift from their template
3. Flag orphan pages (no inbound links from other pages)
4. Identify broken wikilinks (references to pages that don't exist)
5. Identify gaps: topics that appear multiple times in raw/ but have no dedicated wiki page
6. Flag content duplication across multiple pages
7. Recommend consolidation, deletion, or creation of missing pages
8. Append results to `wiki/log.md` with findings and recommendations

## Query Workflow
The agent should synthesize answers from existing wiki knowledge:
1. Read `wiki/index.md` to identify relevant pages for the query
2. Read relevant wiki pages and synthesize an answer
3. Cite sources and reference [[wikilinks]] when appropriate
4. Save comprehensive answers to `outputs/YYYY-MM-DD-query-slug.md`
5. Optionally suggest filing valuable answers back to `wiki/` as new pages or updates to existing pages

## Scheduled Lint (Upkeep)
Lint also runs on a schedule, so the wiki stays clean without anyone remembering to ask:
1. `scripts/wikilint.py` runs first. It needs no model and checks the mechanical rules: broken wikilinks, orphan pages, pages missing from `wiki/index.md`, missing frontmatter, broken asset links, and `raw/` files that were never ingested.
2. `scripts/scheduled-lint.sh` then hands the report to the agent of your choice, which runs the full Lint Workflow above (contradictions, stale claims, gaps, duplication).
3. Results are appended to `wiki/log.md` as `## [YYYY-MM-DD] lint | scheduled`.
An agent running a scheduled lint must only report and recommend. It must not delete pages or rewrite content without a person approving it.

## File Naming Convention
- All lowercase
- Hyphenated (no spaces)
- Meaningful names: `neural-networks.md`, `transformer-architecture.md`
- Match the concept/entity name in the content

## Notion and Other Readers
- Run `python3 scripts/export.py`. It writes `export/<date>/` with standard Markdown links and an `assets/` folder, plus a zip.
- Notion: Settings → Import → Text & Markdown, pick the zip. Pages and images come in together.
- The export is a copy for reading. Keep editing in `wiki/`; re-export when it changes.

## Obsidian Configuration Tips
- Set Obsidian vault to this `wiki-engine/` folder root
- Enable "Wikilinks" and "Use [[Wikilinks]]" in Obsidian settings
- Use Graph View to see cross-link structure
- Set attachment folder path to `raw/assets/` (or keep assets in same raw/ subfolder as source)

## Custom Slash Commands for Wiki Maintenance

When using Copilot CLI or other agents with this wiki, the following custom commands are available to streamline workflows:

### `/ingest <filename>`
**Purpose**: Process and ingest a source document from `raw/` into the wiki structure.

**Usage**: `/ingest raw/MyDocument.md`

**What it does**:
1. Reads the entire source file from `raw/`
2. Extracts key entities, concepts, facts, and relationships
3. Creates or updates markdown pages in `wiki/` following the schema
4. Preserves all asset links (images, videos, scripts)
5. Updates `wiki/index.md` with new entries
6. Appends an entry to `wiki/log.md` with timestamp and source name
7. Discusses key takeaways with the user

**Agent behavior**: Follow the Ingest Workflow (step-by-step above) to completion.

---

### `/lint`
**Purpose**: Audit the entire wiki for quality, coherence, and completeness.

**Usage**: `/lint`

**What it does**:
1. Reads all wiki pages in `wiki/`
2. Identifies and flags:
   - Orphan pages (no inbound wikilinks from other pages)
   - Broken wikilinks (references to pages that don't exist)
   - Content duplication across multiple pages
   - Contradictions or stale claims
   - Missing cross-links and relationships
   - Gaps: topics appearing multiple times in raw/ with no dedicated wiki page
3. Generates a comprehensive audit report
4. Appends findings and recommendations to `wiki/log.md`
5. Summarizes results for the user

**Agent behavior**: Follow the Lint Workflow (systematic review with findings and recommendations).

---

### `/raw`
**Purpose**: Explore and list contents of the `raw/` directory.

**Usage**: `/raw` or `/raw <pattern>` (e.g., `/raw *.md`)

**What it does**:
1. Lists all files in `raw/` and subdirectories
2. Shows file sizes and types (markdown, images, videos, scripts, etc.)
3. Identifies unprocessed source files (not yet ingested)
4. Optionally filters by file pattern (glob syntax)
5. Reports on asset inventory (images, videos, scripts)

**Agent behavior**: Scan and report on raw materials without modification.

---

### `/query <question>`
**Purpose**: Synthesize an answer from existing wiki knowledge.

**Usage**: `/query How do I reset MFA on a contractor account?`

**What it does**:
1. Reads `wiki/index.md` to identify relevant pages
2. Reads relevant wiki pages and synthesizes a comprehensive answer
3. Cites sources and references [[wikilinks]]
4. Saves the answer to `outputs/YYYY-MM-DD-query-slug.md`
5. Optionally suggests new pages or updates to existing pages
6. Presents the answer to the user

**Agent behavior**: Follow the Query Workflow (search, synthesize, cite, save, suggest).

---

### `/help-wiki`
**Purpose**: Show this commands reference and wiki usage guide.

**Usage**: `/help-wiki`

**What it does**:
1. Displays available custom wiki commands and their usage
2. Shows the current wiki stats (number of pages, assets, queries)
3. Links to AGENTS.md for full schema documentation

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `/ingest <file>` | Process a raw source document into wiki pages |
| `/lint` | Audit wiki for quality, orphans, broken links, duplication |
| `/raw [pattern]` | List and explore source files in `raw/` |
| `/query <question>` | Synthesize answer from wiki knowledge |
| `/export` | Plain-Markdown copy with images for Notion and other readers |
| `/help-wiki` | Show wiki commands and usage guide |
