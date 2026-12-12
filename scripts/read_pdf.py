"""Read a PDF into blocks, in reading order.

A PDF only stores where each piece of text and each picture sits on a page. pdftohtml (poppler-utils)
lists them with positions and font sizes, and layout() rebuilds the structure:

  1. Text repeated in the top or bottom band of the pages, and page numbers, are page furniture: left out.
  2. Text at the same height forms a line. A wide gap inside a line splits it into cells.
  3. Two or more lines of cells that line up form a table.
  4. Larger (or bold, short) lines are headings; "1." or "•" starts a step or bullet; other lines join into paragraphs.

The thresholds are in rules.py. Scanned pages (pictures of text) are refused: run OCR first.
"""
import os, re, shutil, subprocess, tempfile
import xml.etree.ElementTree as ET
from collections import Counter

import rules
from sources import Gap


def pdf_text(el):
    out = el.text or ""
    for c in el:
        inner = "".join(c.itertext())
        href = c.get("href", "") if c.tag == "a" else ""
        out += f"[{inner}]({href})" if href.startswith(("http://", "https://", "mailto:")) and inner.strip() else pdf_text(c)
        out += c.tail or ""
    return out


def read_pdf(path, assets):
    """Returns (blocks, notes, removed)."""
    if not shutil.which("pdftohtml"):
        raise Gap("reading PDFs needs pdftohtml (poppler-utils): install it, or ingest the Word original")
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["pdftohtml", "-xml", "-hidden", "-nodrm", "-q", os.path.abspath(path), os.path.join(tmp, "p")],
                           capture_output=True, text=True, errors="replace")
        xml = os.path.join(tmp, "p.xml")
        if r.returncode or not os.path.isfile(xml):
            raise Gap("this PDF cannot be read (" + (r.stderr.strip()[:150] or "pdftohtml failed") + ")")
        with open(xml, encoding="utf-8", errors="replace") as f:
            root = ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", f.read()))
        sizes = {f.get("id"): float(f.get("size", 0)) for f in root.iter("fontspec")}
        pages = []
        for number, page in enumerate(root.findall("page"), 1):
            width, height = float(page.get("width", 0)), float(page.get("height", 0))
            items, pictures = [], 0
            for el in page:
                top, left, w, h = (float(el.get(k, 0)) for k in ("top", "left", "width", "height"))
                if el.tag == "text":
                    text = " ".join(pdf_text(el).split())
                    if not text:
                        continue
                    whole = " ".join("".join(el.itertext()).split())
                    bold = whole == " ".join("".join("".join(b.itertext()) for b in el.iter("b")).split())
                    items.append({"kind": "text", "top": top, "left": left, "right": left + w, "bottom": top + h,
                                  "size": sizes.get(el.get("font"), h), "bold": bold, "text": text})
                elif el.tag == "image":
                    pictures += 1
                    if w * h > rules.PDF_BACKGROUND * width * height:
                        continue  # a full-page background, or a scanned page
                    src = os.path.join(tmp, os.path.basename(el.get("src", "")))
                    if not os.path.isfile(src):
                        raise Gap(f"page {number}: a picture could not be taken out of the PDF")
                    with open(src, "rb") as f:
                        data = f.read()
                    items.append({"kind": "image", "top": top, "left": left, "right": left + w, "bottom": top + h,
                                  "src": assets.add(data, os.path.splitext(src)[1])})
            if pictures and not any(i["kind"] == "text" for i in items):
                raise Gap(f"page {number} is a picture of text (scanned). Run OCR on the PDF first, or ingest the Word original")
            pages.append({"width": width, "height": height, "items": items})
    return layout(pages)


def layout(pages):
    """Turn positioned text and pictures into blocks. Returns (blocks, notes, removed)."""
    notes, removed, blocks = [], [], []

    def band(it, pg):
        return it["top"] < rules.PDF_HEADER_BAND * pg["height"] or it["bottom"] > (1 - rules.PDF_HEADER_BAND) * pg["height"]

    def norm(t):
        return re.sub(r"\d+", "#", t.lower()).strip()
    repeats = Counter()
    for pg in pages:
        repeats.update({norm(i["text"]) for i in pg["items"] if i["kind"] == "text" and band(i, pg)})
    sizes = Counter()
    for pg in pages:
        for i in pg["items"]:
            if i["kind"] == "text":
                sizes[round(i["size"] * 2) / 2] += len(i["text"])
    body = sizes.most_common(1)[0][0] if sizes else 10
    tol = body * 0.9

    lines = []  # in reading order
    for pi, pg in enumerate(pages):
        items = []
        for i in pg["items"]:
            if i["kind"] == "text" and band(i, pg) and (rules.PDF_PAGE_NUMBER.match(i["text"]) or (len(pages) > 1 and repeats[norm(i["text"])] > 1)):
                if i["text"] not in removed:
                    removed.append(i["text"])
                continue
            items.append(i)
        mid = pg["width"] / 2
        left = [i for i in items if i["right"] <= mid]
        right = [i for i in items if i["left"] >= mid]
        aligned = sum(any(abs(a["top"] - b["top"]) < 3 for b in right) for a in left)
        if len(left) >= 5 and len(right) >= 5 and len(left) + len(right) == len(items) and aligned < len(left) / 2:
            notes.append(f"Page {pi + 1} was read as two columns, left then right: check it.")
            columns = [left, right]
        else:
            columns = [items]
        for col in columns:
            current = None
            for i in sorted(col, key=lambda i: (i["top"], i["left"])):
                if i["kind"] == "image":
                    lines.append({"page": pi, "image": i, "top": i["top"], "bottom": i["bottom"], "left": i["left"]})
                    current = None
                    continue
                center = (i["top"] + i["bottom"]) / 2
                if current and abs(center - (current["top"] + current["bottom"]) / 2) < 0.5 * max(i["bottom"] - i["top"], 1):
                    current["items"].append(i)
                    current["bottom"] = max(current["bottom"], i["bottom"])
                    continue
                current = {"page": pi, "items": [i], "top": i["top"], "bottom": i["bottom"]}
                lines.append(current)
    for ln in lines:
        if "image" in ln:
            continue
        cells = []
        for i in sorted(ln["items"], key=lambda i: i["left"]):
            if cells and i["left"] - cells[-1]["right"] < i["size"] * rules.PDF_CELL_GAP:
                cells[-1]["text"] += " " + i["text"]
                cells[-1]["right"] = i["right"]
                cells[-1]["bold"] = cells[-1]["bold"] and i["bold"]
            else:
                cells.append(dict(i))
        if len(cells) >= 2 and rules.TYPED_LIST.match(cells[0]["text"] + " x") and len(cells[0]["text"]) <= 4:
            cells[1]["text"] = cells[0]["text"] + " " + cells[1]["text"]
            cells[1]["marker_left"] = cells[0]["left"]
            cells = cells[1:]
        ln["cells"] = cells
        ln["left"] = cells[0].get("marker_left", cells[0]["left"])
        ln["text_left"] = cells[0]["left"]
        ln["size"] = max(c["size"] for c in cells)
        ln["bold"] = all(c["bold"] for c in cells)
        ln["text"] = " ".join(c["text"] for c in cells)

    item_lefts = sorted({round(ln["left"]) for ln in lines if "cells" in ln and rules.TYPED_LIST.match(ln["text"])})
    clusters = []
    for x in item_lefts:
        if not clusters or x - clusters[-1] > tol:
            clusters.append(x)
    big = sorted({round(ln["size"]) for ln in lines if "cells" in ln and ln["size"] >= body * rules.PDF_HEADING_SIZE}, reverse=True)

    def is_heading(ln):
        if ln["size"] >= body * rules.PDF_HEADING_SIZE:
            return True
        t = ln["text"]
        return ln["bold"] and len(t) <= 80 and len(t.split()) <= 10 and not re.search(r"[.:;,!?]$", t) and not rules.TYPED_LIST.match(t)

    i, prev, in_item, table_note = 0, None, None, False
    while i < len(lines):
        ln = lines[i]
        if "image" in ln:
            blocks.append({"kind": "image", "src": ln["image"]["src"], "alt": "", "under": bool(in_item)})
            prev = None
            i += 1
            continue
        # a data table: two or more rows of separate cells, one cell per column
        if len(ln["cells"]) >= 2 and not rules.TYPED_LIST.match(ln["text"]):
            run, j = [i], i + 1
            while j < len(lines) and "cells" in lines[j] and lines[j]["page"] == ln["page"]:
                cells = lines[j]["cells"]
                if len(cells) >= 2 and not rules.TYPED_LIST.match(lines[j]["text"]):
                    run.append(j)
                elif len(cells) == 1 and cells[0]["left"] > min(c["left"] for c in lines[run[-1]]["cells"]) + tol:
                    run.append(j)  # a cell that wraps onto another line
                else:
                    break
                j += 1
            widest = max((lines[k] for k in run), key=lambda l: (len(l["cells"]), -sum(c["left"] for c in l["cells"])))
            cols = [c["left"] for c in widest["cells"]]
            rows, used = [], i
            for k in run:
                cells = lines[k]["cells"]
                spots = [max([n for n, x in enumerate(cols) if x - tol <= (c["left"] + c["right"]) / 2] or [0]) for c in cells]
                if len(cells) == 1:
                    spots = [max([n for n, x in enumerate(cols) if x - tol <= cells[0]["left"]] or [0])]
                if len(set(spots)) != len(spots) or (len(cells) == 1 and (not rows or spots[0] == 0)):
                    break
                if len(cells) == 1:
                    rows[-1][spots[0]] = (rows[-1][spots[0]] + " " + cells[0]["text"]).strip()
                else:
                    row = [""] * len(cols)
                    for n, c in zip(spots, cells):
                        row[n] = c["text"]
                    rows.append(row)
                used = k + 1
            if len(rows) >= 2:
                blocks.append({"kind": "table", "rows": rows})
                if not table_note:
                    notes.append("Tables in a PDF are rebuilt from text positions: check them against the original.")
                    table_note = True
                prev, in_item, i = None, None, used
                continue
        text = ln["text"]
        marker = rules.TYPED_LIST.match(text)
        gap = ln["top"] - prev["line"]["bottom"] if prev and prev["line"]["page"] == ln["page"] else None
        height = ln["bottom"] - ln["top"]
        new_page = prev and prev["line"]["page"] != ln["page"]
        if is_heading(ln):
            if prev and prev["block"]["kind"] == "heading" and gap is not None and gap < height * 0.6 and abs(prev["line"]["size"] - ln["size"]) < 0.5:
                prev["block"]["text"] += " " + text
            else:
                rank = big.index(round(ln["size"])) + 1 if round(ln["size"]) in big else len(big) + 1
                blocks.append({"kind": "heading", "text": text, "level": rank})
                in_item = None
            prev = {"block": blocks[-1], "line": ln}
        elif marker:
            level = 1 + sum(1 for c in clusters if ln["left"] - c > tol)
            mark = marker.group(1)
            ordered = mark[0].isdigit()
            blocks.append({"kind": "item", "level": level, "ordered": ordered, "number": int(mark[:-1]) if ordered else None,
                           "text": marker.group(2)})
            in_item = ln
            prev = {"block": blocks[-1], "line": ln}
        else:
            last = prev["block"] if prev else None
            joins = last is not None and last["kind"] in ("para", "item") and abs(prev["line"]["size"] - ln["size"]) < 1 and (
                (gap is not None and (gap < height * rules.PDF_PARAGRAPH_GAP or (text[:1].islower() and gap < height * 1.2)))
                or (new_page and not re.search(r"[.!?:]$", last["text"])))
            if joins and last["kind"] == "item":
                joins = ln["left"] >= in_item["text_left"] - tol
            if joins:
                last["text"] = (last["text"][:-1] if last["text"].endswith("-") and last["text"][-2:-1].isalpha() else last["text"] + " ") + text
            else:
                under = bool(in_item) and ln["left"] >= in_item["text_left"] - tol
                blocks.append({"kind": "para", "text": text, "under": under})
                if not under:
                    in_item = None
            prev = {"block": blocks[-1], "line": ln}
        i += 1
    return blocks, notes, removed
