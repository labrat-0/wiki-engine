#!/usr/bin/env python3
"""Write the Word templates and filled-in examples into source-templates/, from templates/*.md.

  python3 scripts/make_templates.py

For each page type (one per file in templates/) it writes:
  <type>.dotx                    the template staff start from (opening it makes a new document)
  Example - <type> - ....docx    a made-up, filled-in example of what good looks like

Guidance sits in Word comments, which the engine ignores, so it never reaches the wiki. Every
[bracketed] prompt must be filled in or deleted: the engine refuses a document that still has one.
Run it again after changing the headings in templates/.
"""
import os, struct, sys, tempfile, zipfile, zlib
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import docx_export as dx  # noqa: E402
import info  # noqa: E402

NS = (dx.W + ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
TEMPLATE_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"
DOCUMENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"

# ---- what the template asks for, per section: (guidance comment, prompt lines)
# A prompt line is ("text" | "step" | "substep" | "bullet" | "picture", words).

GUIDE = {
    "title": "The page title: what this is or does, in a few words. Example: Reset a shared mailbox password. "
             "Save the finished document in your department's folder. Fill in or delete every [bracketed] line: "
             "a document with one left in is sent back.",
    "summary": "One sentence: what this is and who it is for. It becomes the page's summary.",
    "When to Use": "The request, error message or event that starts this task. Quote error messages exactly.",
    "Before You Start": "What people need first: access, tools, information or links. One per bullet.",
    "Steps": "One action per step, using Word's numbering. Name buttons and menus exactly as they appear on screen. "
             "Paste each screenshot on its own line directly under its step, in line with text (not floating). "
             "Type warnings before the step they apply to. End with how to confirm it worked.",
    "Troubleshooting": "Common problems and what to do about each. A two-column table (Problem, Fix) works well.",
    "References": "Documents and links this one relies on, each with a name that says what it is.",
    "What It Does": "What people use it for, in plain words.",
    "Who Uses It": "The roles or teams that use it.",
    "Access": "How to get access, and who approves it.",
    "Common Tasks": "Short how-tos. A task with several steps deserves its own process document.",
    "Scope": "Who and what the policy applies to.",
    "Rules": "One rule per bullet, each a clear statement people can follow.",
    "Exceptions": "When the rules don't apply, and who can approve an exception.",
    "Details": "The main content, in short paragraphs or bullets.",
    "Open Questions": "Anything unknown or still being decided.",
}
PROMPTS = {
    "When to Use": [("text", "[The request, error or event that starts this task]")],
    "Before You Start": [("bullet", "[Access, tool or information needed]"), ("bullet", "[Another one, or delete this line]")],
    "Steps": [("step", "[Action: one thing to do. Name the button or menu exactly as it appears]"),
              ("picture", "[Paste the screenshot for this step here, or delete this line]"),
              ("step", "[Warning first, if there is one: what to know before acting. Then the action]"),
              ("substep", "[A sub-step, if the action has parts, or delete this line]"),
              ("step", "[How to confirm it worked: what you should now see]")],
    "Troubleshooting": [("text", "[What goes wrong, and what to do about it]")],
    "References": [("bullet", "[Name of a document or link this one relies on]")],
    "What It Does": [("text", "[What people use it for]")],
    "Scope": [("text", "[Who and what it applies to]")],
    "Rules": [("bullet", "[One rule, as a clear statement]"), ("bullet", "[Another rule, or delete this line]")],
    "Details": [("text", "[The main content]")],
}
OPTIONAL = [("text", "[Write here, or delete this heading and this line]")]

# ---- the made-up examples: (file name, title, summary, {section: lines})

EXAMPLES = {
    "process": ("Connect a laptop to the office printer", "How staff add the office printer to their laptop.", {
        "When to Use": [("text", "A new laptop, or the printer is missing from the print list.")],
        "Before You Start": [("bullet", "The laptop is connected to the office network."),
                             ("bullet", "The printer's name, shown on the label on its front.")],
        "Steps": [("step", "Open Settings and select Printers & scanners."), ("image", "window"),
                  ("step", "Select Add device and wait for the list to fill."), ("image", "list"),
                  ("step", "Warning: don't pick an entry ending in FAX. Select the office printer by its name."),
                  ("substep", "If it asks for a driver, select Install."),
                  ("step", "Print a test page: select the printer, then Print a test page. A page should come out.")],
        "Troubleshooting": [("table", [["Problem", "Fix"], ["The printer isn't listed", "Reconnect to the office network and select Refresh."],
                                       ["The test page is blank", "Ask the Technology service desk to check the toner."]])],
        "References": [("bullet", "Office network: how to connect")],
    }),
    "system": ("Service desk portal", "The website where staff report problems and request equipment.", {
        "What It Does": [("text", "Staff use it to report problems, request equipment and follow the progress of their requests.")],
        "Who Uses It": [("text", "All staff raise requests; the service desk team answers them.")],
        "Access": [("text", "Every staff account has access. Sign in with your work account.")],
        "Common Tasks": [("bullet", "Report a problem: New request, then Something is broken."),
                         ("bullet", "Check a request: My requests, then select it.")],
        "References": [("bullet", "Report a problem with your laptop")],
    }),
    "policy": ("Password policy", "The rules every staff account's password must follow.", {
        "Scope": [("text", "All staff accounts, on every system that uses a work sign-in.")],
        "Rules": [("bullet", "Use at least 14 characters."), ("bullet", "Never share your password, including with the service desk."),
                  ("bullet", "Turn on sign-in approval in the authenticator app.")],
        "Exceptions": [("text", "Shared device accounts, approved by the Technology manager.")],
    }),
    "topic": ("Your first week", "What new staff can expect in their first week, and where to find help.", {
        "Details": [("text", "On day one you collect your laptop and badge from reception, then meet your manager."),
                    ("text", "During the week you complete the online induction and set up your accounts."),
                    ("bullet", "Day one: laptop, badge, meet your manager"), ("bullet", "Day two to five: induction modules")],
        "Open Questions": [("text", "Parking arrangements are still being decided.")],
    }),
}


def png(kind):
    """A small made-up screenshot: a window with a title bar and either a button or a list."""
    w, h = 480, 240
    px = [[(244, 245, 247)] * w for _ in range(h)]

    def box(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                px[y][x] = c
    box(0, 0, w, 28, (40, 70, 120))
    if kind == "window":
        box(24, 52, 200, 80, (210, 214, 222)); box(24, 96, 300, 116, (220, 224, 230))
        box(24, 168, 150, 200, (40, 110, 200))
    else:
        for i in range(4):
            box(24, 52 + i * 40, 440, 80 + i * 40, (226, 230, 236) if i != 1 else (190, 215, 245))
    raw = b"".join(b"\0" + bytes(c for p in row for c in p) for row in px)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Doc:
    def __init__(self):
        self.body, self.comments, self.media = [], [], []

    def para(self, text, style=None, number=None, level=0, note=None):
        props = (f'<w:pStyle w:val="{style}"/>' if style else "") + (
            f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="{number}"/></w:numPr>' if number else "")
        run = f'<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
        if note:
            n = len(self.comments)
            self.comments.append(note)
            run = (f'<w:commentRangeStart w:id="{n}"/>{run}<w:commentRangeEnd w:id="{n}"/>'
                   f'<w:r><w:commentReference w:id="{n}"/></w:r>')
        self.body.append(f'<w:p>{"<w:pPr>" + props + "</w:pPr>" if props else ""}{run}</w:p>')

    def lines(self, items):
        for kind, value in items:
            if kind == "text" or kind == "picture":
                self.para(value)
            elif kind == "step":
                self.para(value, number=1)
            elif kind == "substep":
                self.para(value, number=1, level=1)
            elif kind == "bullet":
                self.para(value, number=2)
            elif kind == "image":
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
                    f.write(png(value))
                rid = f"rImg{len(self.media) + 1}"
                self.body.append(dx.picture(f.name, rid, len(self.media) + 1))
                self.media.append((rid, f"image{len(self.media) + 1}.png", f.name))
            elif kind == "table":
                self.body.append(dx.table(["| " + " | ".join(r) + " |" for r in value]))

    def save(self, path, template):
        document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{"".join(self.body)}'
                    '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1200" w:right="1200" w:bottom="1200" w:left="1200"/></w:sectPr></w:body></w:document>')
        numbering = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {dx.W}>'
                     '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>'
                     '<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl><w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/>'
                     '<w:pPr><w:ind w:left="1440" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
                     '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/>'
                     '<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>'
                     '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num></w:numbering>')
        comments = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments {dx.W}>' + "".join(
            f'<w:comment w:id="{n}" w:author="Wiki Engine" w:initials="WE"><w:p><w:r><w:t xml:space="preserve">{escape(c)}</w:t></w:r></w:p></w:comment>'
            for n, c in enumerate(self.comments)) + "</w:comments>")
        types = dx.CT.replace(DOCUMENT_TYPE, TEMPLATE_TYPE if template else DOCUMENT_TYPE).replace(
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
            '<Default Extension="png" ContentType="image/png"/>'
            '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
            '<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/>')
        rels = dx.RELS.split('<Relationship Id="rId2"')[0] + "</Relationships>"
        docrels = dx.DOCRELS.replace("</Relationships>",
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/>'
            + "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>'
                      for rid, name, _ in self.media) + "</Relationships>")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in (("[Content_Types].xml", types), ("_rels/.rels", rels), ("word/_rels/document.xml.rels", docrels),
                               ("word/styles.xml", dx.STYLES), ("word/numbering.xml", numbering), ("word/comments.xml", comments),
                               ("word/document.xml", document)):
                z.writestr(name, data)
            for _, name, src in self.media:
                z.write(src, "word/media/" + name)
                os.remove(src)


def build(kind):
    heads, required = info.sections(ROOT, kind)
    folder = os.path.join(ROOT, "source-templates")
    doc = Doc()
    doc.para("[Title: what this is, for example Reset a shared mailbox password]", "Title", note=GUIDE["title"])
    doc.para("[One sentence: what this is and who it is for]", note=GUIDE["summary"])
    for head in heads:
        doc.para(head, "Heading1", note=GUIDE.get(head))
        doc.lines(PROMPTS.get(head, OPTIONAL))
    written = [os.path.join(folder, f"{kind}.dotx")]
    doc.save(written[0], template=True)
    if kind in EXAMPLES:
        title, summary, sections = EXAMPLES[kind]
        ex = Doc()
        ex.para(title, "Title")
        ex.para(summary)
        for head in heads:
            if head in sections:
                ex.para(head, "Heading1")
                ex.lines(sections[head])
        written.append(os.path.join(folder, f"Example - {kind} - {title}.docx"))
        ex.save(written[-1], template=False)
    return written


if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "source-templates"), exist_ok=True)
    for kind in info.kinds(ROOT):
        for path in build(kind):
            print("wrote", os.path.relpath(path, ROOT))
