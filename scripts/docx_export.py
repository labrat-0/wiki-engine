#!/usr/bin/env python3
"""Export every wiki page as a Word document into wiki-docx/ (no dependencies).

Why: Copilot Studio and Microsoft 365 Copilot read Word, PDF and PowerPoint from SharePoint,
but not Markdown. Keep wiki-docx/ in the same SharePoint library and point the agent at it.

Usage:
  python3 scripts/docx_export.py         # or: python3 wiki.py export --docx
The watcher refreshes wiki-docx/ after every ingest when WIKI_DOCX=1 is set.
"""
import os, re, struct, sys, urllib.parse, zipfile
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
HERE = WIKI  # the folder of the page being converted, for its picture links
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


def picture(path, rid, number):
    """An inline image at its place in the page, no wider than the text column."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
    elif data[:2] == b"\xff\xd8":
        i, w, h = 2, 4, 3
        while i + 9 < len(data) and data[i] == 0xFF:
            if data[i + 1] in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                break
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    elif data[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", data[6:10])
    else:
        return None
    cx = min(w * 9525, 6_000_000)
    cy = int(cx * h / max(w, 1))
    size = f'cx="{cx}" cy="{cy}"'
    return (f'<w:p><w:r><w:drawing><wp:inline xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            f'<wp:extent {size}/><wp:docPr id="{number}" name="Image {number}"/>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{number}" name="Image {number}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext {size}/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def convert(md, media):
    """media collects (relationship id, file name in the package, source path)."""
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
        image = re.match(r"^\s*!\[[^\]]*\]\(([^)\s]+)\)\s*$", l)
        if image and not re.match(r"^[a-z]+:", image.group(1)):
            path = os.path.normpath(os.path.join(HERE, urllib.parse.unquote(image.group(1))))
            rid = f"rImg{len(media) + 1}"
            xml = picture(path, rid, len(media) + 1) if os.path.isfile(path) else None
            if xml:
                media.append((rid, f"image{len(media) + 1}{os.path.splitext(path)[1].lower()}", path))
                body.append(xml)
                i += 1
                continue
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
    pages = []  # (folder relative to wiki/, file name): wiki-docx/ mirrors wiki/, department by department
    for dp, dirs, files in os.walk(WIKI):
        dirs.sort()
        pages += [(os.path.relpath(dp, WIKI), f) for f in sorted(files) if f.endswith(".md") and not (dp == WIKI and f == "log.md")]
    for folder, f in pages:
        with open(os.path.join(WIKI, folder, f), encoding="utf-8") as fh:
            t = re.search(r"^title:\s*(.+)$", fh.read(3000), re.M)
        if t:
            TITLES[f[:-3].lower()] = t.group(1).strip().strip("'\"")
    for folder, f in pages:
        media = []
        global HERE
        HERE = os.path.join(WIKI, folder)
        with open(os.path.join(HERE, f), encoding="utf-8") as fh:
            title, doc = convert(fh.read(), media)
        name = os.path.normpath(os.path.join(folder, os.path.splitext(f)[0] + ".docx")); keep.add(name)
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + escape(title or name[:-5]) + '</dc:title><dc:creator>Wiki Engine</dc:creator></cp:coreProperties>')
        with zipfile.ZipFile(os.path.join(OUT, name), "w", zipfile.ZIP_DEFLATED) as z:
            types = "".join(f'<Default Extension="{e}" ContentType="image/{t}"/>' for e, t in (("png", "png"), ("jpg", "jpeg"), ("jpeg", "jpeg"), ("gif", "gif")))
            z.writestr("[Content_Types].xml", CT.replace("<Override", types + "<Override", 1)); z.writestr("_rels/.rels", RELS)
            links = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{m}"/>' for rid, m, _ in media)
            z.writestr("word/_rels/document.xml.rels", DOCRELS.replace("</Relationships>", links + "</Relationships>"))
            for _, m, path in media:
                z.write(path, "word/media/" + m)
            z.writestr("word/styles.xml", STYLES)
            z.writestr("word/document.xml", doc); z.writestr("docProps/core.xml", core)
        n += 1
    for dp, _, files in os.walk(OUT):  # remove Word copies of pages that no longer exist
        for f in files:
            rel = os.path.normpath(os.path.relpath(os.path.join(dp, f), OUT))
            if f.endswith(".docx") and rel not in keep:
                os.remove(os.path.join(dp, f))
    print(f"wrote {n} Word documents to wiki-docx/")


if __name__ == "__main__":
    main()
