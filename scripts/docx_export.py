#!/usr/bin/env python3
"""Export every wiki page as a Word document into wiki-docx/ (no dependencies).

Why: Copilot Studio and Microsoft 365 Copilot read Word, PDF and PowerPoint from SharePoint,
but not Markdown. Keep wiki-docx/ in the same SharePoint library and point the agent at it.

Usage:
  python3 scripts/docx_export.py         # or: python3 wiki.py export --docx
The watcher refreshes wiki-docx/ after every ingest when WIKI_DOCX=1 is set.
"""
import os, re, sys, zipfile
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI, OUT = os.path.join(ROOT, "wiki"), os.path.join(ROOT, "wiki-docx")

CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
DOCRELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
TITLES = {}  # page slug -> its real title, so links read "Entra ID", not "Entra Id"
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def style(sid, name, size, bold=False, color="000000", before=0, after=120):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:qFormat/>'
            f'<w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="{after}"/>{"<w:outlineLvl w:val=\"%d\"/>" % (int(sid[-1]) - 1) if sid.startswith("Heading") else ""}</w:pPr>'
            f'<w:rPr>{"<w:b/>" if bold else ""}<w:color w:val="{color}"/><w:sz w:val="{size}"/></w:rPr></w:style>')


STYLES = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}>'
          '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
          '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
          + style("Title", "Title", 44, True, "1F2937", 0, 200) + style("Heading1", "heading 1", 32, True, "1F3A8A", 240, 120)
          + style("Heading2", "heading 2", 26, True, "1F3A8A", 200, 80) + style("Heading3", "heading 3", 23, True, "374151", 160, 60)
          + '<w:style w:type="table" w:styleId="Grid"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'
          + "".join(f'<w:{b} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>' for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
          + '</w:tblBorders></w:tblPr></w:style></w:styles>')


def runs(text):
    """Inline Markdown -> Word runs: **bold**, *italic*, `code`, [[links]], [text](url)."""
    text = re.sub(r"!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", lambda m: f"[Image: {os.path.splitext(os.path.basename(m.group(1)))[0]}]", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", lambda m: f"[Image: {m.group(1) or 'image'}]", text)
    text = re.sub(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or TITLES.get(m.group(1).strip().lower(), m.group(1).replace("-", " ").title()), text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: m.group(1) if m.group(2).endswith(".md") or m.group(2).startswith("#") else f"{m.group(1)} ({m.group(2)})", text)
    out = []
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)", text):
        if not part:
            continue
        rpr = ""
        if part.startswith("**") and part.endswith("**"):
            part, rpr = part[2:-2], "<w:b/>"
        elif part.startswith("`") and part.endswith("`"):
            part, rpr = part[1:-1], '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, rpr = part[1:-1], "<w:i/>"
        out.append(f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(text, sty=None, indent=0):
    ppr = (f'<w:pStyle w:val="{sty}"/>' if sty else "") + (f'<w:ind w:left="{indent}" w:hanging="280"/>' if indent else "")
    return f'<w:p>{"<w:pPr>" + ppr + "</w:pPr>" if ppr else ""}{runs(text)}</w:p>'


def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows if not re.match(r"^\|?\s*:?-{2,}", r.strip())]
    xml = '<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/><w:tblW w:w="5000" w:type="pct"/></w:tblPr>'
    for i, row in enumerate(cells):
        xml += "<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="0" w:type="auto"/></w:tcPr>{para("**" + c + "**" if i == 0 and c else c)}</w:tc>' for c in row) + "</w:tr>"
    return xml + "</w:tbl>" + para("")


def convert(md):
    title = None
    if md.startswith("---"):
        end = md.find("\n---", 3)
        fm = md[3:end] if end > 0 else ""
        m = re.search(r"^title:\s*(.+)$", fm, re.M)
        title = m.group(1).strip().strip("'\"") if m else None
        md = md[end + 4:] if end > 0 else md
    body, lines, i = [], md.splitlines(), 0
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    lines = md.splitlines()
    while i < len(lines):
        l = lines[i].rstrip()
        if l.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(f'<w:p><w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/><w:sz w:val="19"/></w:rPr><w:t xml:space="preserve">{escape(lines[i])}</w:t></w:r></w:p>')
                i += 1
        elif l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i]); i += 1
            body.append(table(rows)); continue
        elif m := re.match(r"^(#{1,6})\s+(.*)", l):
            level = len(m.group(1))
            if level == 1 and (title is None or m.group(2).strip() == title):
                title = m.group(2).strip()
                body.append(para(title, "Title"))
            else:
                body.append(para(m.group(2), f"Heading{min(level - 1 if level > 1 else 1, 3)}"))
        elif m := re.match(r"^(\s*)[-*+]\s+(.*)", l):
            body.append(para("•  " + m.group(2), indent=360 + len(m.group(1)) * 120))
        elif m := re.match(r"^(\s*)(\d+)[.)]\s+(.*)", l):
            body.append(para(f"{m.group(2)}.  " + m.group(3), indent=360 + len(m.group(1)) * 120))
        elif l.startswith(">"):
            body.append(para("*" + l.lstrip("> ").strip() + "*", indent=360) if l.lstrip("> ").strip() else para(""))
        elif l.strip():
            body.append(para(l.strip()))
        i += 1
    if title and not any('w:val="Title"' in b for b in body):
        body.insert(0, para(title, "Title"))
    return title, (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(body)}'
                   '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')


def main():
    os.makedirs(OUT, exist_ok=True)
    keep, n = set(), 0
    for f in os.listdir(WIKI):
        if f.endswith(".md"):
            t = re.search(r"^title:\s*(.+)$", open(os.path.join(WIKI, f), encoding="utf-8").read(3000), re.M)
            if t:
                TITLES[f[:-3].lower()] = t.group(1).strip().strip("'\"")
    for f in sorted(os.listdir(WIKI)):
        if not f.endswith(".md") or f == "log.md":
            continue
        title, doc = convert(open(os.path.join(WIKI, f), encoding="utf-8").read())
        name = os.path.splitext(f)[0] + ".docx"; keep.add(name)
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + escape(title or name[:-5]) + '</dc:title><dc:creator>Wiki Engine</dc:creator></cp:coreProperties>')
        with zipfile.ZipFile(os.path.join(OUT, name), "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", CT); z.writestr("_rels/.rels", RELS)
            z.writestr("word/_rels/document.xml.rels", DOCRELS); z.writestr("word/styles.xml", STYLES)
            z.writestr("word/document.xml", doc); z.writestr("docProps/core.xml", core)
        n += 1
    for f in os.listdir(OUT):  # remove Word copies of pages that no longer exist
        if f.endswith(".docx") and f not in keep:
            os.remove(os.path.join(OUT, f))
    print(f"wrote {n} Word documents to wiki-docx/")


if __name__ == "__main__":
    main()
