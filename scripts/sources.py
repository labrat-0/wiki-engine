"""Read a document into blocks, in reading order. The readers live in read_word.py, read_pdf.py
and read_markdown.py; this file holds what they share.

Each block is a dict with a "kind":
  heading  text, level         a heading (level 0 is Word's Title style, 9 a bold line used as a heading)
  para     text, under, quote  a paragraph; "under" means it belongs to the step above it
  item     text, level, ordered, number   a numbered step or a bullet
  image    src, alt, under     a picture, where the source has it
  table    rows                a data table
  code     text, lang, under   a code block, kept exactly
  meta     text, why           a header line or separator: left out of the page, listed in the log

Nothing here calls a model: the same file always gives the same blocks.
"""
import hashlib, os, re

import rules


class Gap(Exception):
    """The document cannot be read completely, so it is not ingested. The message says why."""


def advice(path):
    ext = os.path.splitext(path)[1].lower()
    return f"{ext or 'this file type'} is not supported: " + rules.ADVICE.get(ext, rules.ADVICE_OTHER)


def plain(text):
    """Text without Markdown decoration, for titles and comparisons."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return " ".join(re.sub(r"[*_`#]+", "", text).split())


def clean(text):
    """Collapse spaces, drop invisible characters and empty lines."""
    text = re.sub(r"[​‌‍﻿]", "", text.replace(" ", " "))
    lines = [" ".join(l.split()) for l in text.split("\n")]
    return "\n".join(l for l in lines if l)


_RAW_IMAGES = {}  # path -> (size, mtime, sha256): pictures already in raw/ are reused, not copied


class Assets:
    """Pictures taken out of Word and PDF files, saved in outputs/assets/. Named by content, so a
    name never implies an order, and the same picture is stored once."""

    def __init__(self, root, rel, save=True):
        self.root, self.save = root, save
        self.folder = os.path.join(root, "outputs", "assets", hashlib.sha256(rel.encode("utf-8")).hexdigest()[:16])

    def in_raw(self, sha):
        for dp, _, files in os.walk(os.path.join(self.root, "raw")):
            for f in sorted(files):
                if os.path.splitext(f)[1].lower() not in rules.IMAGE_EXT:
                    continue
                path = os.path.join(dp, f)
                st = os.stat(path)
                known = _RAW_IMAGES.get(path)
                if not known or known[:2] != (st.st_size, st.st_mtime):
                    with open(path, "rb") as fh:
                        known = _RAW_IMAGES[path] = (st.st_size, st.st_mtime, hashlib.sha256(fh.read()).hexdigest())
                if known[2] == sha:
                    return path
        return None

    def add(self, data, ext):
        """Save a picture; returns its path from the wiki-engine folder."""
        sha = hashlib.sha256(data).hexdigest()
        path = self.in_raw(sha) or os.path.join(self.folder, sha + ext.lower())
        if self.save and not os.path.exists(path):
            os.makedirs(self.folder, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        return os.path.relpath(path, self.root).replace(os.sep, "/")


def tidy(blocks, cleanup=True):
    """Typed numbering becomes real steps; header lines and separators become meta (left out, logged)."""
    for b in blocks:
        if b["kind"] == "para" and not b.get("quote"):
            m = rules.TYPED_LIST.match(b["text"])
            if m:
                mark = m.group(1)
                ordered = mark[0].isdigit()
                b.update(kind="item", level=1, ordered=ordered, number=int(mark[:-1]) if ordered else None, text=m.group(2))
                b.pop("under", None)
    if not cleanup:
        return blocks
    seen = 0
    for b in blocks:
        text = plain(b.get("text", "")) if b["kind"] in ("para", "heading") else ""
        if b["kind"] == "para" and rules.SEPARATOR_LINE.match(text):
            b.update(kind="meta", why="separator line")
        elif seen < rules.HEADER_WINDOW and b["kind"] == "para" and text and (rules.HEADER_LINE.match(text) or rules.DATE_LINE.match(text)):
            b.update(kind="meta", why="header line")
        if b["kind"] in ("item", "image", "table", "code") or (b["kind"] == "heading" and seen > 0):
            seen = rules.HEADER_WINDOW  # the document has started: stop looking for header lines
        seen += 1
    return blocks


def read(root, rel, save_assets=True, cleanup=True):
    """Read one source. Returns dict(blocks, notes, removed, front)."""
    from read_markdown import read_markdown
    from read_pdf import read_pdf
    from read_word import read_word
    ext = os.path.splitext(rel)[1].lower()
    path = os.path.join(root, rel)
    assets = Assets(root, rel, save_assets)
    front, removed = None, []
    try:
        if ext == ".docx":
            blocks, notes = read_word(path, assets)
        elif ext == ".pdf":
            blocks, notes, removed = read_pdf(path, assets)
        elif ext in (".md", ".markdown"):
            blocks, notes, front = read_markdown(path, root, rel, assets)
        else:
            raise Gap(advice(rel))
    except Gap:
        raise
    except Exception as e:  # a damaged file stops the ingest; a page is never half built
        raise Gap(f"could not read the file ({e.__class__.__name__}: {e})")
    blocks = tidy(blocks, cleanup)
    prompt = next((b["text"] for b in blocks if b["kind"] in ("heading", "para", "item") and rules.TEMPLATE_PROMPT.match(b["text"].strip())), None)
    if prompt:
        raise Gap(f"the template prompt {prompt} is still in the document: replace it or delete it")
    removed += [b["text"] for b in blocks if b["kind"] == "meta"]
    if not any(b["kind"] != "meta" for b in blocks):
        raise Gap("no content found")
    return {"blocks": blocks, "notes": notes, "removed": removed, "front": front}


def guess(blocks, rel):
    """Title, type and summary, for documents that do not give them."""
    content = [b for b in blocks if b["kind"] != "meta"]
    title = os.path.splitext(os.path.basename(rel))[0]
    first = content[0] if content else None
    if first and (first["kind"] == "heading" or (first["kind"] == "para" and len(first["text"]) <= 120 and not first["text"].endswith("."))):
        title = plain(first["text"])
    kind = "process" if any(b["kind"] == "item" and b.get("ordered") for b in content) else "topic"
    summary = next((plain(b["text"]) for b in content[1:4] if b["kind"] == "para" and len(b["text"].split()) >= 5), "")
    return {"title": title, "type": kind, "summary": summary}


def describe(b):
    """One block as a line of text, for `python3 wiki.py show`."""
    k = b["kind"]
    if k == "heading":
        return f"heading {b['level']}: {b['text']}"
    if k == "item":
        return (f"step {b['number']}" if b.get("ordered") else "bullet") + f" (level {b['level']}): {b['text']}"
    if k == "image":
        return f"picture{' (under the step)' if b.get('under') else ''}: {b['src']}"
    if k == "table":
        return "table:\n" + "\n".join("    | " + " | ".join(r) + " |" for r in b["rows"])
    if k == "code":
        return f"code {b.get('lang', '')}:\n" + "\n".join("    " + l for l in b["text"].split("\n"))
    if k == "meta":
        return f"LEFT OUT ({b['why']}): {b['text']}"
    return ("quote" if b.get("quote") else "text") + (" (under the step)" if b.get("under") else "") + f": {b['text']}"
