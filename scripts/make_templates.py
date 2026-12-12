#!/usr/bin/env python3
"""Write one Word template per page type into source-templates/, from templates/*.md.

Each template is just the page's headings with a short prompt under each. The title goes in the
first line; the department comes from the folder the finished document is saved in.

Run again after changing the headings in templates/.
"""
import os, sys, zipfile
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import docx_export as dx
import info

W = dx.W
PROMPTS = {
    "When to Use": "[The request, error or event that starts this task]",
    "Before You Start": "[Access, tools and links needed]",
    "Steps": "[One action. Screenshot directly below, in line with the text]",
    "Troubleshooting": "[What goes wrong, and what to do]",
    "Details": "[The main content]",
    "What It Does": "[What people use it for]",
    "Scope": "[Who and what it applies to]",
    "Rules": "[One rule per line]",
    "References": "[Links and documents this one relies on, each with a name that says what it is]",
}
NUMBERING = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}>'
             + "".join(f'<w:abstractNum w:abstractNumId="{i}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/>'
                       f'<w:lvlText w:val="{text}"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
                       for i, (fmt, text) in enumerate((("decimal", "%1."), ("bullet", "•"))))
             + '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>')


def p(text, style=None, number=None):
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + (
        f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{number}"/></w:numPr>' if number else "")
    return f'<w:p>{"<w:pPr>" + props + "</w:pPr>" if props else ""}<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def build(kind):
    heads, required = info.sections(ROOT, kind)
    body = [p("[Title: what this is, for example Reset a shared mailbox password]", "Title"),
            p("[One sentence: what this is and who it is for]")]
    for head in heads:
        if head == "Images":
            continue
        body.append(p(head, "Heading1"))
        number = 1 if head == "Steps" else 2 if head in ("Rules", "Before You Start") else None
        body.append(p(PROMPTS.get(head, "[Write here, or delete this heading]" if head not in required else "[Write here]"), number=number))
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{"".join(body)}'
                '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200"/></w:sectPr></w:body></w:document>')
    types = dx.CT.replace("<Override PartName=\"/docProps/core.xml\" ContentType=\"application/vnd.openxmlformats-package.core-properties+xml\"/>",
                          '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>')
    rels = dx.RELS.split('<Relationship Id="rId2"')[0] + "</Relationships>"
    docrels = dx.DOCRELS.replace("</Relationships>", '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>')
    path = os.path.join(ROOT, "source-templates", f"{kind}.docx")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in (("[Content_Types].xml", types), ("_rels/.rels", rels), ("word/_rels/document.xml.rels", docrels),
                           ("word/styles.xml", dx.STYLES), ("word/numbering.xml", NUMBERING), ("word/document.xml", document)):
            z.writestr(name, data)
    return path


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "source-templates"), exist_ok=True)
    for kind in info.kinds(ROOT):
        print("wrote", os.path.relpath(build(kind), ROOT))
