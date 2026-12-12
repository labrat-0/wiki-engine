"""Read a Word (.docx) document into blocks, in document order.

A .docx file is a zip of XML. word/document.xml holds the text in order; styles.xml says which
paragraphs are headings; numbering.xml says which are numbered steps or bullets; pictures sit in
word/media/ and are tied to their place in the text by relationship ids.

Kept: headings, numbered and bulleted lists (with their real numbers and levels), pictures where
they appear, data tables, links and bold words. Tables used only for layout are read cell by cell.
Not read: page headers and footers, footnotes and comments.
"""
import posixpath, re, urllib.parse, zipfile
import xml.etree.ElementTree as ET

import rules
from sources import Gap, clean

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "v": "urn:schemas-microsoft-com:vml",
      "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
      "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006"}


def q(name):
    """"w:p" -> the full XML tag name."""
    prefix, local = name.split(":")
    return "{%s}%s" % (NS[prefix], local)


def val(el, attr="w:val"):
    return el.get(q(attr)) if el is not None else None


def part_links(z, part):
    """Relationship id -> (target, is it outside the file)."""
    folder, name = posixpath.split(part)
    path = posixpath.join(folder, "_rels", name + ".rels")
    out = {}
    if path in z.namelist():
        for el in ET.fromstring(z.read(path)):
            target, external = el.get("Target", ""), el.get("TargetMode") == "External"
            if not external:
                target = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(folder, urllib.parse.unquote(target)))
            out[el.get("Id")] = (target, external)
    return out


def pick(alternate):
    """mc:AlternateContent holds one picture or shape several ways: use the first, never all."""
    for tag in ("mc:Choice", "mc:Fallback"):
        found = alternate.find(q(tag))
        if found is not None:
            return found
    return ET.Element("none")


def letters(n, upper):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(97 + r) + s
    return s.upper() if upper else s


def roman(n, upper):
    out = ""
    for value, sym in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"),
                       (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= value:
            out, n = out + sym, n - value
    return out.upper() if upper else out


def heading_styles(z):
    """Style id -> heading level (0 for Title), following "based on" links; style id -> list numbering."""
    heading, based, numbered = {}, {}, {}
    if "word/styles.xml" in z.namelist():
        for st in ET.fromstring(z.read("word/styles.xml")).findall(q("w:style")):
            sid = st.get(q("w:styleId"))
            name = (val(st.find(q("w:name"))) or "").lower()
            outline = val(st.find(f"{q('w:pPr')}/{q('w:outlineLvl')}"))
            found = re.match(r"heading (\d)$", name)
            if name == "title":
                heading[sid] = 0
            elif found:
                heading[sid] = int(found.group(1))
            elif outline and outline.isdigit() and int(outline) < 9:
                heading[sid] = int(outline) + 1
            if val(st.find(q("w:basedOn"))):
                based[sid] = val(st.find(q("w:basedOn")))
            numpr = st.find(f"{q('w:pPr')}/{q('w:numPr')}")
            if numpr is not None and numpr.find(q("w:numId")) is not None:
                numbered[sid] = (val(numpr.find(q("w:numId"))), val(numpr.find(q("w:ilvl"))) or "0")

    def level(sid, depth=0):
        if sid is None or depth > 6:
            return None
        return heading[sid] if sid in heading else level(based.get(sid), depth + 1)
    return level, numbered


def list_formats(z):
    """(list id, level) -> (number format, first number)."""
    formats = {}
    if "word/numbering.xml" not in z.namelist():
        return formats
    numbering = ET.fromstring(z.read("word/numbering.xml"))
    abstract = {}
    for a in numbering.findall(q("w:abstractNum")):
        for lvl in a.findall(q("w:lvl")):
            start = val(lvl.find(q("w:start"))) or "1"
            abstract[a.get(q("w:abstractNumId")), lvl.get(q("w:ilvl"))] = (
                val(lvl.find(q("w:numFmt"))) or "decimal", int(start) if start.isdigit() else 1)
    for num in numbering.findall(q("w:num")):
        nid, aid = num.get(q("w:numId")), val(num.find(q("w:abstractNumId")))
        for (a, lvl), fmt in abstract.items():
            if a == aid:
                formats[nid, lvl] = fmt
        for override in num.findall(q("w:lvlOverride")):
            start = val(override.find(q("w:startOverride")))
            key = (nid, override.get(q("w:ilvl")))
            if start and start.isdigit() and key in formats:
                formats[key] = (formats[key][0], int(start))
    return formats


def read_word(path, assets):
    """Returns (blocks, notes)."""
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise Gap("this is not a readable .docx file (an old .doc renamed?): open it in Word and save it as .docx")
    with z:
        return WordReader(z, assets).read()


class WordReader:
    def __init__(self, z, assets):
        self.z, self.assets = z, assets
        self.names = set(z.namelist())
        if "word/document.xml" not in self.names:
            raise Gap("no document body found")
        self.links = part_links(z, "word/document.xml")
        self.style_level, self.styled_list = heading_styles(z)
        self.formats = list_formats(z)
        self.counters = {}    # list id -> {level: last number}
        self.in_step = False  # the last block was a step, so pictures and indented text belong to it
        self.blocks, self.notes = [], []

    def read(self):
        body = ET.fromstring(self.z.read("word/document.xml")).find(q("w:body"))
        if body.find(f".//{q('w:footnoteReference')}") is not None or body.find(f".//{q('w:endnoteReference')}") is not None:
            self.notes.append("Footnotes are not included: move anything important into the text.")
        if body.find(f".//{q('wp:anchor')}") is not None:
            self.notes.append("Some pictures float on the page. They are placed where they are anchored in the text: check them.")
        self.walk(body)
        return self.blocks, self.notes

    # ---- the document, top to bottom

    def walk(self, el):
        for c in el:
            if c.tag == q("w:p"):
                self.paragraph(c)
            elif c.tag == q("w:tbl"):
                self.table(c)
            elif c.tag in (q("w:sectPr"), q("w:del"), q("w:moveFrom"), q("w:sdtPr"), q("w:tcPr")):
                continue
            elif c.tag == q("mc:AlternateContent"):
                self.walk(pick(c))
            else:
                self.walk(c)  # content controls, tracked insertions and other wrappers

    def table(self, tbl):
        rows = [tr.findall(q("w:tc")) for tr in tbl.findall(q("w:tr"))]

        def simple(tc):  # one line of text, no pictures, lists or tables inside
            if any(tc.find(f".//{q(t)}") is not None for t in ("w:tbl", "w:numPr", "a:blip", "v:imagedata")):
                return False
            filled = [p for p in tc.iter(q("w:p")) if "".join(t.text or "" for t in p.iter(q("w:t"))).strip()]
            return len(filled) <= 1
        if max((len(r) for r in rows), default=0) >= 2 and len(rows) >= 2 and all(simple(tc) for r in rows for tc in r):
            out = []
            for r in rows:
                cells = []
                for tc in r:
                    pieces = []
                    for p in tc.iter(q("w:p")):
                        self.runs(p, pieces)
                    cells.append(self.text_of([x for x in pieces if x[0] == "t"])[0].replace("\n", " "))
                out.append(cells)
            if any(c for r in out for c in r):
                self.blocks.append({"kind": "table", "rows": out})
            self.in_step = False
        else:  # a table used for layout: its content, cell by cell, in reading order
            for r in rows:
                for tc in r:
                    self.walk(tc)

    def paragraph(self, p):
        ppr = p.find(q("w:pPr"))
        style = val(ppr.find(q("w:pStyle"))) if ppr is not None else None
        level = self.style_level(style)
        outline = val(ppr.find(q("w:outlineLvl"))) if ppr is not None else None
        if level is None and outline and outline.isdigit() and int(outline) < 9:
            level = int(outline) + 1
        numpr = ppr.find(q("w:numPr")) if ppr is not None else None
        num = None
        if numpr is not None and numpr.find(q("w:numId")) is not None:
            num = (val(numpr.find(q("w:numId"))), val(numpr.find(q("w:ilvl"))) or "0")
        elif style in self.styled_list:
            num = self.styled_list[style]
        fmt = self.formats.get(num) if num and num[0] != "0" else None
        if fmt and fmt[0] == "none":
            fmt = None
        ind = ppr.find(q("w:ind")) if ppr is not None else None
        indented = ind is not None and int(val(ind, "w:left") or val(ind, "w:start") or "0") > 0

        pieces = []
        self.runs(p, pieces)
        first = True  # the paragraph's own role (heading, step, text) goes to its first piece of text
        buffer = []
        for piece in pieces + [("end",)]:
            if piece[0] == "t":
                buffer.append(piece)
                continue
            text, bold = self.text_of(buffer)
            buffer = []
            if text:
                self.add_text(text, bold, level, num, fmt, indented, first)
                first = False
            if piece[0] == "img":
                if first and fmt:
                    self.add_text("", False, level, num, fmt, indented, True)  # a numbered line holding only a picture
                    first = False
                self.blocks.append(dict(piece[1], under=self.in_step))
            elif piece[0] == "box":
                self.paragraph(piece[1])  # a paragraph inside a text box

    def add_text(self, text, bold, level, num, fmt, indented, first):
        if not first:
            self.blocks.append({"kind": "para", "text": text, "under": self.in_step})
        elif level is not None:
            self.blocks.append({"kind": "heading", "text": text, "level": level})
            self.in_step = False
        elif fmt:
            counter = self.counters.setdefault(num[0], {})
            depth = int(num[1]) if num[1].isdigit() else 0
            counter[depth] = counter.get(depth, fmt[1] - 1) + 1
            for deeper in [k for k in counter if k > depth]:
                del counter[deeper]  # a new step restarts its sub-steps
            n, kind = counter[depth], fmt[0]
            block = {"kind": "item", "level": depth + 1, "ordered": kind.startswith("decimal"), "number": n, "text": text}
            if kind in ("lowerLetter", "upperLetter"):
                block["text"] = f"{letters(n, kind[0] == 'u')}. {text}"
            elif kind in ("lowerRoman", "upperRoman"):
                block["text"] = f"{roman(n, kind[0] == 'u')}. {text}"
            self.blocks.append(block)
            self.in_step = True
        elif bold and len(text) <= rules.BOLD_HEADING_MAX_CHARS and len(text.split()) <= rules.BOLD_HEADING_MAX_WORDS \
                and not re.search(r"[.:;,!?]$", text) and "\n" not in text:
            self.blocks.append({"kind": "heading", "text": text, "level": 9})  # a bold line used as a heading
            self.in_step = False
        else:
            under = self.in_step and indented  # indented text after a step belongs to that step
            self.blocks.append({"kind": "para", "text": text, "under": under})
            self.in_step = under

    # ---- text inside a paragraph

    def runs(self, el, out):
        """Collect, in order: ("t", text, bold), ("img", picture block), ("box", paragraph)."""
        for c in el:
            t = c.tag
            if t == q("w:r"):
                b = c.find(f"{q('w:rPr')}/{q('w:b')}")
                bold = b is not None and val(b) not in ("0", "false", "off")
                for x in c:
                    self.run_part(x, bold, out)
            elif t == q("w:hyperlink"):
                inner = []
                self.runs(c, inner)
                text = "".join(i[1] for i in inner if i[0] == "t").strip()
                target, external = self.links.get(c.get(q("r:id")), (None, False))
                if text and target and external:
                    out.append(("t", f"[{text}]({target.replace(' ', '%20').replace(')', '%29')})", False))
                    out.extend(i for i in inner if i[0] != "t")
                else:
                    out.extend(inner)
            elif t in (q("w:del"), q("w:moveFrom"), q("w:pPr"), q("w:rPr"), q("w:sdtPr")):
                continue  # deleted text and formatting
            elif t == q("mc:AlternateContent"):
                self.runs(pick(c), out)
            else:
                self.runs(c, out)

    def run_part(self, x, bold, out):
        t = x.tag
        if t == q("w:t"):
            out.append(("t", x.text or "", bold))
        elif t in (q("w:tab"), q("w:ptab")):
            out.append(("t", " ", bold))
        elif t in (q("w:br"), q("w:cr")):
            if val(x, "w:type") != "page":
                out.append(("t", "\n", False))
        elif t == q("w:noBreakHyphen"):
            out.append(("t", "-", bold))
        elif t in (q("w:drawing"), q("w:pict"), q("w:object")):
            self.drawing(x, out)
        elif t == q("mc:AlternateContent"):
            for y in pick(x):
                self.run_part(y, bold, out)

    def drawing(self, d, out):
        props = d.find(f".//{q('wp:docPr')}")
        alt = " ".join((props.get("descr") or props.get("title") or "").split()) if props is not None else ""

        def visit(e):
            if e.tag in (q("a:blip"), q("v:imagedata")):
                rid = e.get(q("r:embed")) or e.get(q("r:link")) or e.get(q("r:id"))
                if rid:
                    out.append(("img", self.picture(rid, alt)))
            elif e.tag == q("w:txbxContent"):
                out.extend(("box", p) for p in e.iter(q("w:p")))
            elif e.tag == q("mc:AlternateContent"):
                visit(pick(e))
            else:
                for c in e:
                    visit(c)
        visit(d)

    def picture(self, rid, alt):
        target, external = self.links.get(rid, (None, False))
        if not target:
            raise Gap(f"a picture's link is broken (relationship {rid})")
        if external:
            raise Gap(f"a picture is linked from outside the document ({target[:80]}): insert it into the document instead")
        if target not in self.names:
            raise Gap(f"a picture is missing from the file ({target})")
        ext = posixpath.splitext(target)[1].lower()
        if ext in (".emf", ".wmf") and not any("EMF" in n for n in self.notes):
            self.notes.append("Some pictures are EMF/WMF drawings, which browsers cannot show: replace them with PNG screenshots.")
        return {"kind": "image", "src": self.assets.add(self.z.read(target), ext), "alt": alt}

    @staticmethod
    def text_of(pieces):
        """Join text pieces; wrap bold words in ** unless the whole paragraph is bold. Returns (text, all bold)."""
        merged = []
        for _, s, b in pieces:
            if merged and merged[-1][1] == b:
                merged[-1][0] += s
            else:
                merged.append([s, b])
        filled = [m for m in merged if m[0].strip()]
        all_bold = bool(filled) and all(b for _, b in filled)
        out = ""
        for s, b in merged:
            if b and not all_bold and s.strip() and "\n" not in s:
                out += s[:len(s) - len(s.lstrip())] + f"**{s.strip()}**" + s[len(s.rstrip()):]
            else:
                out += s
        return clean(out), all_bold
