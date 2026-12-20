# How the engine works (for whoever maintains it)

Plain Python 3.8+, no packages to install. PDFs need `pdftohtml` from poppler-utils.

## The five steps

```
raw/Technology/Email/Reset password.docx
  1. read    -> blocks in reading order     read_word.py / read_pdf.py / read_markdown.py
  2. tidy    -> header lines set aside      sources.py (tidy), rules in rules.py
  3. label   -> title, type, department     info.py
  4. build   -> wiki/Technology/Email/reset-password.md, index, Related    build.py
  5. check   -> every block present, in order, or nothing is recorded   order.py, wiki.py (check)
```

`wiki.py` runs the steps for each new or changed document and keeps `.wiki-state.json` (which documents are built).

## Files

| File | What it does | Lines |
|---|---|---|
| `wiki.py` | Commands: watch, ingest, show, labels, lint, asked, export, status, doctor | ~330 |
| `scripts/rules.py` | **Every adjustable rule**, as plain lists and numbers | ~90 |
| `scripts/sources.py` | What the readers share: the block format, picture saving, tidy, guessing labels | ~165 |
| `scripts/read_word.py` | Word: headings, numbering, pictures, tables, links | ~365 |
| `scripts/read_pdf.py` | PDF: rebuilds lines, tables, headings and lists from positions | ~245 |
| `scripts/read_markdown.py` | Markdown: front matter, lists, code, tables, pictures | ~190 |
| `scripts/info.py` | Labels: folders, front matter, `labels.csv`, guesses | ~70 |
| `scripts/build.py` | Writes the page, the index and Related lists, and the log entry | ~265 |
| `scripts/order.py` | Checks a page holds every block of its document, in order | ~110 |
| `scripts/wikilint.py` | The health check | ~180 |
| `scripts/export.py`, `docx_export.py` | Notion copy; Word copies for SharePoint and Copilot Studio | |
| `scripts/make_templates.py` | Writes the Word templates in `source-templates/` from `templates/` | |
| `tests/test_engine.py` | Tests on made-up documents | |

## Blocks

Every reader turns a document into a list of blocks, so everything after step 1 is the same for all formats:

| kind | holds | becomes |
|---|---|---|
| `heading` | text, level | `###` heading, or a template section when the name matches |
| `para` | text, under (belongs to the step above) | paragraph |
| `item` | text, level, ordered, number | numbered step or bullet, with its real number |
| `image` | src, alt, under | picture, indented under its step |
| `table` | rows | Markdown table |
| `code` | text, lang | fenced code block |
| `meta` | text, why | left out of the page, listed in `wiki/log.md` |

## To change something

| You want to | Change |
|---|---|
| Drop another header label, such as "Reviewed date:" | `HEADER_LABELS` in `rules.py` |
| Treat a heading such as "How to" as the Steps section | `SECTION_ALIASES` in `rules.py` |
| Read another file type | Add a `read_<type>.py` returning blocks, then add it to `read()` in `sources.py` and `SUPPORTED` in `rules.py` |
| Fix how PDF tables or headings are found | The `PDF_` numbers in `rules.py`, then `layout()` in `read_pdf.py` |
| Change when lint lists pages that may cover the same thing, or documents as out of date | `SIMILAR_TITLE`, `SIMILAR_TAGS`, `OLD_AFTER_DAYS` in `rules.py` |
| Change page sections | `templates/*.md`, then `python3 scripts/make_templates.py` |
| Change how pages look | `render()` and `build_page()` in `build.py` |

## When a document comes out wrong

1. `python3 wiki.py show "raw/Technology/the document.docx"` prints every block the engine read, in order, with its kind.
   If the blocks are wrong, the problem is in the reader. If they are right, it is in `build.py`.
2. Fix it, then run the tests: `python3 -m unittest discover tests`.
3. Add a test with a small made-up document that shows the problem, so it stays fixed.
