"""Every rule you may want to adjust, in one place. Change a list here, then run the tests:

    python3 -m unittest discover tests
"""
import re

# ---- Which files are read ------------------------------------------------------------------

SUPPORTED = (".docx", ".pdf", ".md", ".markdown")

# What to tell people about files that are not read. Anything not listed gets the last line.
ADVICE = {
    ".doc": "save it as .docx",
    ".dotx": "it is a template: open it, fill it in, and save the new document as .docx",
    ".rtf": "save it as .docx",
    ".odt": "save it as .docx",
    ".pages": "export it as .docx",
    ".txt": "rename it to .md",
    ".htm": "save it as .pdf",
    ".html": "save it as .pdf",
}
ADVICE_OTHER = "save it as .docx, .pdf or .md"

# Pictures sitting in raw/ are kept for pages to show; they are not documents.
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".svg", ".webp", ".emf", ".wmf"}

# ---- Header lines left out of pages --------------------------------------------------------
# Old documents often start with who wrote or approved them and when. Those lines are left out
# of the page and listed in wiki/log.md. Only the first HEADER_WINDOW blocks are checked, and
# checking stops at the first step, picture, table or second heading.

HEADER_WINDOW = 20
HEADER_LABELS = [
    "author", "authors", "owner", "approver", "approved by", "approved on", "reviewed by", "reviewer",
    "created", "created by", "created on", "prepared by", "written by", "editor", "updated", "updated by",
    "modified", "modified by", "last updated", "last modified", "last reviewed", "last edited", "last saved",
    "date", "version", "revision", "rev", "status", "classification",
    "document id", "document number", "document no", "document owner", "document version", "doc id", "doc no",
]
# A line counts as a header line when it starts with one of the labels above followed by ":" or "#".
HEADER_LINE = re.compile(r"^(" + "|".join(re.escape(l) for l in sorted(HEADER_LABELS, key=len, reverse=True)) + r")\s*[:#]", re.I)

# A line that is only a date and/or a time, such as "Thursday, March 20, 2025" or "11:04 AM".
DATE_LINE = re.compile(
    r"^((mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?"
    r"((jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}|\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4})?"
    r"\s*(\d{1,2}:\d{2}(:\d{2})?\s*([ap]\.?m\.?)?)?$", re.I)

# A line made only of repeated symbols, such as "=========": left out anywhere in a document.
SEPARATOR_LINE = re.compile(r"^[=\-_*~#.·•]{3,}$")

# ---- Steps and bullets typed by hand --------------------------------------------------------
# A paragraph starting like this becomes a step ("1." or "1)") or a bullet (the symbols).
TYPED_LIST = re.compile(r"^([•▪●◦·▸►■□○✓\-–*]|\d{1,3}[.)])\s+(.*)$", re.S)

# A bold line this short, with no closing punctuation, is treated as a heading.
BOLD_HEADING_MAX_CHARS = 60
BOLD_HEADING_MAX_WORDS = 8

# ---- Template prompts left in a document ---------------------------------------------------
# A line that is only a bracketed prompt, such as "[Write here]", was never filled in: the document is refused.
TEMPLATE_PROMPT = re.compile(r"^\[[^\]]{3,}\]$")

# ---- Page sections -------------------------------------------------------------------------
# Source headings that mean the same as a template section. The template's own names always work.
SECTION_ALIASES = {
    "procedure": "Steps",
    "instructions": "Steps",
    "prerequisites": "Before You Start",
    "requirements": "Before You Start",
    "reference": "References",
    "related documents": "References",
    "see also": "References",
}

# ---- Health check (lint) ------------------------------------------------------------------
# Two pages may cover the same thing, so their steps or rules may disagree, when they are the same type and
# their titles share this share of their words, or they share this many tags (folder names do not count).
SIMILAR_TITLE = 0.6
SIMILAR_TAGS = 3
TITLE_STOPWORDS = {"a", "an", "and", "the", "to", "of", "for", "in", "on", "or", "with", "how", "your", "my", "is"}
# A document whose newest date in its header lines ("Last reviewed: 2023-05-01") is older than this many days
# is listed as possibly out of date. Documents with no date are not listed.
OLD_AFTER_DAYS = 365

# How page types are named in wiki/index.md.
TYPE_NAMES = {"process": "Processes", "system": "Systems", "policy": "Policies", "topic": "Topics"}

# ---- PDF layout ----------------------------------------------------------------------------
# PDFs only store where text sits on a page, so structure is rebuilt from positions and sizes.

PDF_HEADER_BAND = 0.08         # top and bottom 8% of a page: where page headers and footers sit
PDF_PAGE_NUMBER = re.compile(r"^(page\s*)?\d{1,4}(\s*(of|/)\s*\d{1,4})?$", re.I)
PDF_HEADING_SIZE = 1.15        # text this much larger than the body text is a heading
PDF_CELL_GAP = 1.2             # a gap wider than this many font sizes splits a line into table cells
PDF_PARAGRAPH_GAP = 0.5        # a gap under this many line heights continues the same paragraph
PDF_BACKGROUND = 0.85          # a picture covering this much of a page is a background, not content
