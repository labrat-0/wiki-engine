"""Tests on made-up documents only. Run from the wiki-engine folder: python3 -m unittest discover tests"""
import csv, os, re, shutil, struct, subprocess, sys, tempfile, unittest, zipfile, zlib
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
MODULES = ("wiki", "build", "info", "order", "sources", "docx_export", "make_templates")
OFFICE = bool(shutil.which("libreoffice") and shutil.which("pdftohtml"))


def png(rgb):
    w, h = 40, 12
    raw = b"".join(b"\0" + bytes(rgb) * w for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


# ---- a small Word writer, so the Word tests need nothing installed

NSDECL = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')


def r(text, bold=False):
    return f'<w:r>{"<w:rPr><w:b/></w:rPr>" if bold else ""}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def img(rid):
    return (f'<w:r><w:drawing><wp:inline><wp:docPr id="1" name="p" descr="Screen {rid}"/><a:graphic><a:graphicData>'
            f'<pic:pic><pic:blipFill><a:blip r:embed="{rid}"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')


def p(content="", style=None, num=None, level=0, indent=None):
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + (
        f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="{num}"/></w:numPr>' if num else "") + (
        f'<w:ind w:left="{indent}"/>' if indent else "")
    body = content if content.startswith("<") else r(content)
    return f'<w:p>{"<w:pPr>" + props + "</w:pPr>" if props else ""}{body}</w:p>'


def table(rows):
    return "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc>{c}</w:tc>" for c in row) + "</w:tr>" for row in rows) + "</w:tbl>"


def docx(path, body, images=()):
    styles = "".join(f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/></w:style>'
                     for sid, name in (("Title", "Title"), ("Heading1", "heading 1"), ("Heading2", "heading 2")))
    numbering = ('<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/></w:lvl>'
                 '<w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>')
    rels = "".join(f'<Relationship Id="img{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/i{n}.png"/>'
                   for n, _ in enumerate(images))
    rels += '<Relationship Id="web" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="https://example.com/help" TargetMode="External"/>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="png" ContentType="image/png"/></Types>')
        z.writestr("word/document.xml", f'<w:document {NSDECL}><w:body>{body}</w:body></w:document>')
        z.writestr("word/styles.xml", f'<w:styles {NSDECL}>{styles}</w:styles>')
        z.writestr("word/numbering.xml", f'<w:numbering {NSDECL}>{numbering}</w:numbering>')
        z.writestr("word/_rels/document.xml.rels", f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        for n, data in enumerate(images):
            z.writestr(f"word/media/i{n}.png", data)


class Engine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for name in ("wiki.py", "scripts", "templates"):
            src = os.path.join(HERE, name)
            (shutil.copytree if os.path.isdir(src) else shutil.copy)(src, os.path.join(self.tmp, name))
        for d in ("raw", "wiki", "outputs"):
            os.makedirs(self.path(d))
        open(self.path("wiki", "log.md"), "w").close()
        for m in MODULES:
            sys.modules.pop(m, None)
        sys.path.insert(0, self.tmp)
        import wiki
        self.wiki, self.said = wiki, []
        wiki.say = self.said.append

    def tearDown(self):
        sys.path[:] = [x for x in sys.path if not x.startswith(self.tmp)]
        shutil.rmtree(self.tmp)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def read(self, *parts):
        with open(self.path(*parts), encoding="utf-8") as f:
            return f.read()

    def ingest(self, *names):
        return self.wiki.ingest([f"raw/{n}" for n in names], self.state)

    @property
    def state(self):
        if not hasattr(self, "_state"):
            self._state = {"ingested": {}}
        return self._state

    def page_for(self, name):
        for dp, _, files in os.walk(self.path("wiki")):
            for f in files:
                text = self.read(dp, f)
                if f'"raw/{name}"' in text.split("\n---", 1)[0]:
                    return text
        self.fail(f"no page for {name}: {self.said}")

    def assertInOrder(self, text, parts):
        positions = [text.find(x) for x in parts]
        self.assertNotIn(-1, positions, f"missing {[x for x in parts if x not in text]} in:\n{text}")
        self.assertEqual(positions, sorted(positions), text)

    # ---------------------------------------------------------------- Word

    def word_document(self, name="IT/printer.docx"):
        os.makedirs(os.path.dirname(self.path("raw", name)), exist_ok=True)
        body = "".join([
            p("Connect the demo printer", "Title"),
            p("Author: Sample Person"), p("Thursday, March 20, 2025"), p("=========="),
            p("This adds the demo printer to a new starter's laptop."),
            p("Steps", "Heading1"),
            p(r("Open ") + r("Settings", bold=True) + r(" and choose Printers.") + img("img0"), num=1),
            p("Wait for the device list.", num=1, level=1),
            p("Select Add device.", num=1),
            p(img("img1")),
            p("The list can take a minute to fill.", indent=720),
            p(r("Read the ") + f'<w:hyperlink r:id="web">{r("printer guide")}</w:hyperlink>' + r("."), num=1),
            p("4. Print a test page to confirm."),
            table([[p("Inside a layout table") + p(img("img2"))]]),
            p("Troubleshooting", "Heading1"),
            table([[p("Problem"), p("Fix")], [p("Not listed"), p("Reconnect the network")]]),
        ])
        docx(self.path("raw", name), body, [png((200, 0, 0)), png((0, 200, 0)), png((0, 0, 200))])

    def test_word_keeps_everything_in_order(self):
        self.word_document()
        self.assertTrue(self.ingest("IT/printer.docx"), self.said)
        page = self.page_for("IT/printer.docx")
        head, body = page.split("\n---\n", 1)
        self.assertIn('title: "Connect the demo printer"', head)
        self.assertIn('department: "IT"', head)
        self.assertInOrder(body, [
            "# Connect the demo printer", "## Summary", "This adds the demo printer",
            "## Steps", "1. Open **Settings** and choose Printers.", "![Screen img0]",
            "   - Wait for the device list.", "2. Select Add device.", "   ![Screen img1]",
            "   The list can take a minute to fill.", "3. Read the [printer guide](https://example.com/help).",
            "4. Print a test page to confirm.", "Inside a layout table", "![Screen img2]",
            "## Troubleshooting", "| Problem | Fix |", "| Not listed | Reconnect the network |", "## Related", "## Sources"])
        self.assertNotIn("Author:", body)
        self.assertNotIn("=====", body)
        self.assertIn("left out as header lines: 'Author: Sample Person'; 'Thursday, March 20, 2025'; '=========='", self.read("wiki", "log.md"))
        self.assertTrue(os.path.isfile(self.path("wiki", "IT", "connect-the-demo-printer.md")))

    def test_same_page_every_time(self):
        self.word_document()
        self.ingest("IT/printer.docx")
        def pages():
            return {os.path.join(dp, f): self.read(dp, f) for dp, _, fs in os.walk(self.path("wiki")) for f in fs if f != "log.md"}
        first = pages()
        self.state["ingested"].clear()
        self.ingest("IT/printer.docx")
        self.assertEqual(first, pages())

    def test_word_copy_carries_the_pictures(self):
        self.word_document()
        self.ingest("IT/printer.docx")
        subprocess.run([sys.executable, self.path("scripts", "docx_export.py")], check=True, capture_output=True)
        with zipfile.ZipFile(self.path("wiki-docx", "IT", "connect-the-demo-printer.docx")) as z:
            self.assertEqual(len([n for n in z.namelist() if n.startswith("word/media/")]), 3)

    def test_linked_picture_is_refused(self):
        body = p("Steps", "Heading1") + p(r("Open it") + img("web"), num=1)
        docx(self.path("raw", "linked.docx"), body)
        self.assertFalse(self.ingest("linked.docx"))
        self.assertTrue(any("linked from outside" in s for s in self.said), self.said)

    # ---------------------------------------------------------------- templates, folders and labels

    def test_word_template(self):
        os.makedirs(self.path("source-templates"))
        subprocess.run([sys.executable, self.path("scripts", "make_templates.py")], check=True, capture_output=True)
        with zipfile.ZipFile(self.path("source-templates", "process.dotx")) as z:
            parts = {n: z.read(n).decode() for n in z.namelist()}

        def save(answers):
            doc = parts["word/document.xml"]
            for old, new in answers.items():
                doc = doc.replace(old, new)
            os.makedirs(self.path("raw", "Front desk"), exist_ok=True)
            with zipfile.ZipFile(self.path("raw", "Front desk", "badge.docx"), "w") as z:
                for n, data in dict(parts, **{"word/document.xml": doc}).items():
                    z.writestr(n, data)
        save({"[Title: what this is, for example Reset a shared mailbox password]": "Reset the demo badge"})
        self.assertFalse(self.ingest("Front desk/badge.docx"), "prompts left in")
        self.assertTrue(any("template prompt" in x for x in self.said), self.said)
        save({"[Title: what this is, for example Reset a shared mailbox password]": "Reset the demo badge",
              "[One sentence: what this is and who it is for]": "Front desk staff reset a badge that stopped working.",
              "[The request, error or event that starts this task]": "A badge stops working.",
              "[Access, tool or information needed]": "Badge console access", "[Another one, or delete this line]": "",
              "[Action: one thing to do. Name the button or menu exactly as it appears]": "Open the console",
              "[Paste the screenshot for this step here, or delete this line]": "",
              "[Warning first, if there is one: what to know before acting. Then the action]": "Select the badge and choose Reset",
              "[A sub-step, if the action has parts, or delete this line]": "",
              "[How to confirm it worked: what you should now see]": "The badge shows Active",
              "[What goes wrong, and what to do about it]": "Ask the front desk lead",
              "[Name of a document or link this one relies on]": "Badge policy"})
        self.assertTrue(self.ingest("Front desk/badge.docx"), self.said)
        head, body = self.page_for("Front desk/badge.docx").split("\n---\n", 1)
        self.assertIn('department: "Front desk"', head)
        self.assertInOrder(body, ["Front desk staff reset", "## When to Use", "A badge stops", "## Before You Start", "- Badge console",
                                  "## Steps", "1. Open the console", "## Troubleshooting", "Ask the front desk lead",
                                  "## References", "Badge policy", "- Department: Front desk"])

    def test_examples_build_on_their_own_page_type(self):
        os.makedirs(self.path("source-templates"))
        subprocess.run([sys.executable, self.path("scripts", "make_templates.py")], check=True, capture_output=True)
        os.makedirs(self.path("raw", "Technology"))
        for f in os.listdir(self.path("source-templates")):
            if f.startswith("Example"):
                shutil.copy(self.path("source-templates", f), self.path("raw", "Technology", f))
            kind = f.split(" - ")[1] if f.startswith("Example") else None
            if kind:
                self.assertTrue(self.ingest("Technology/" + f), self.said)
                self.assertIn(f"type: {kind}", self.page_for("Technology/" + f))
        shutil.copy(self.path("source-templates", "process.dotx"), self.path("raw", "Technology", "blank.docx"))
        self.assertFalse(self.ingest("Technology/blank.docx"), "an unfilled template is sent back")

    def test_folders_become_department_and_section(self):
        self.word_document("IT/Printers/a.docx")
        self.word_document("HR/a.docx")
        self.assertTrue(self.ingest("IT/Printers/a.docx", "HR/a.docx"), self.said)
        self.assertTrue(os.path.isfile(self.path("wiki", "IT", "Printers", "connect-the-demo-printer.md")))
        self.assertTrue(os.path.isfile(self.path("wiki", "HR", "connect-the-demo-printer-hr.md")), "names stay unique across departments")
        self.assertIn('section: "Printers"', self.page_for("IT/Printers/a.docx"))
        self.assertInOrder(self.read("wiki", "index.md"), ["## HR", "](HR/connect-the-demo-printer-hr.md) (process)",
                                                           "## IT", "### Printers", "](IT/Printers/connect-the-demo-printer.md)"])

    def test_renamed_folder_leaves_stale_pages_for_lint(self):
        self.word_document("IT/a.docx")
        self.ingest("IT/a.docx")
        os.rename(self.path("raw", "IT"), self.path("raw", "Technology"))
        self.ingest("Technology/a.docx")
        self.assertTrue(os.path.isfile(self.path("wiki", "Technology", "connect-the-demo-printer-technology.md")))
        report = subprocess.run([sys.executable, self.path("scripts", "wikilint.py")], capture_output=True, text=True).stdout
        self.assertIn("Pages whose document is gone", report)
        self.assertIn("raw/IT/a.docx", report)

    def test_lint_lists_overlaps_old_documents_and_unanswered_questions(self):
        os.makedirs(self.path("raw", "IT"))
        with open(self.path("raw", "IT", "a.md"), "w") as f:
            f.write("# Reset your email password\n\nLast reviewed: 2020-01-05\n\n## Steps\n\n1. Open the portal\n")
        with open(self.path("raw", "IT", "b.md"), "w") as f:
            f.write("# Reset email password\n\n## Steps\n\n1. Call the help desk\n")
        self.assertTrue(self.ingest("IT/a.md", "IT/b.md"), self.said)
        page = [os.path.join(dp, f) for dp, _, fs in os.walk(self.path("wiki", "IT")) for f in fs][0]
        link = os.path.relpath(page, self.path("outputs")).replace(os.sep, "/")
        with open(self.path("outputs", "answer.md"), "w") as f:
            f.write(f"1. Open the portal\n\nSources: [page]({link})\n")
        with open(self.path("outputs", "gap.md"), "w") as f:
            f.write("The wiki doesn't cover that yet.\n")
        self.assertEqual(self.wiki.asked("How do I reset\nmy password?", self.path("outputs", "answer.md")), 0)
        self.assertEqual(self.wiki.asked("How do I order a laptop?", self.path("outputs", "gap.md")), 0)
        self.assertEqual(self.wiki.asked("Anything", self.path("raw", "IT", "a.md")), 1, "answers must be in outputs/")
        log = self.read("wiki", "log.md")
        self.assertIn("] query | How do I reset my password?\n- answer: outputs/answer.md\n- pages: IT/", log)
        self.assertIn("] query | How do I order a laptop?\n- answer: outputs/gap.md\n- not covered", log)
        report = subprocess.run([sys.executable, self.path("scripts", "wikilint.py")], capture_output=True, text=True).stdout
        overlap = report.split("## Pages that may cover the same thing")[1].split("\n## ")[0]
        self.assertIn("similar titles", overlap)
        old = report.split("## Documents that may be out of date")[1].split("\n## ")[0]
        self.assertIn("- raw/IT/a.md: dated 2020-01-05", old)
        self.assertNotIn("b.md", old)
        gaps = report.split("## Questions the wiki could not answer")[1]
        self.assertIn("- How do I order a laptop?", gaps)
        self.assertNotIn("reset", gaps)

    def test_label_sheet(self):
        self.word_document("HR/leave.docx")
        self.wiki.labels()
        with open(self.path("labels.csv"), encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["file"], "raw/HR/leave.docx")
        self.assertEqual((rows[0]["title"], rows[0]["type"]), ("Connect the demo printer", "process"))
        rows[0].update(title="Book leave", tags="leave, forms")
        with open(self.path("labels.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        self.assertEqual(self.wiki.pending(self.state), ["raw/HR/leave.docx"])
        self.ingest("HR/leave.docx")
        head = self.page_for("HR/leave.docx").split("\n---\n", 1)[0]
        self.assertIn('title: "Book leave"', head)
        self.assertIn('tags: ["HR", "leave", "forms"]', head)
        self.assertEqual(self.wiki.pending(self.state), [])
        self.assertInOrder(self.read("wiki", "index.md"), ["## HR", "[Book leave](HR/book-leave.md) (process)"])

    def test_require_info_refuses_guesses(self):
        self.word_document("plain.docx")
        self.wiki.REQUIRE_LABELS = True
        self.assertFalse(self.ingest("plain.docx"))
        self.assertTrue(any("labels missing" in x for x in self.said), self.said)

    # ---------------------------------------------------------------- Markdown

    def test_markdown(self):
        with open(self.path("raw", "shot.png"), "wb") as f:
            f.write(png((9, 9, 9)))
        with open(self.path("raw", "notes.md"), "w") as f:
            f.write("---\ntitle: Printer notes\ntype: process\nsummary: Help desk notes.\ntags: [printer]\n---\n"
                    "Use these when a printer stops.\n\nFirst steps\n-----------\n\n1. Check the cable\n   - and the power light\n"
                    "2. Run this:\n\n   ```bash\n   lpstat -p\n   # lists printers\n   ```\n\n   ![The queue](shot.png)\n\n"
                    "3. Restart the spooler\n\n| Code | Meaning |\n|---|---|\n| E1 | Paper \\| jam |\n\n<!-- private -->\n> Keep spare toner.\n")
        self.assertTrue(self.ingest("notes.md"), self.said)
        head, body = self.page_for("notes.md").split("\n---\n", 1)
        self.assertIn('title: "Printer notes"', head)
        self.assertNotIn("Use these", head)
        self.assertInOrder(body, ["Help desk notes.", "Use these when", "### First steps", "1. Check the cable",
                                  "   - and the power light", "2. Run this:", "   ```bash", "   # lists printers\n   ```",
                                  "   ![The queue](../raw/shot.png)", "3. Restart the spooler", "| E1 | Paper \\| jam |", "> Keep spare toner."])
        self.assertNotIn("private", body)

    def test_other_formats_are_not_read(self):
        for name in ("deck.pptx", "old.doc", "sheet.xlsx"):
            open(self.path("raw", name), "w").close()
        self.assertEqual(self.wiki.files()[0], [])
        self.assertEqual(len(self.wiki.files()[1]), 3)
        self.assertFalse(self.ingest("old.doc"))
        self.assertTrue(any("save it as .docx" in s for s in self.said))

    # ---------------------------------------------------------------- PDF

    def test_pdf_layout(self):
        import read_pdf

        def text(t, top, left, size=10, bold=False, width=None):
            w = width or len(t) * size * 0.5
            return {"kind": "text", "top": top, "left": left, "right": left + w, "bottom": top + size * 1.2, "size": size, "bold": bold, "text": t}
        page = lambda items: {"width": 600, "height": 800, "items": items}
        pages = [page([text("Demo Corp handbook", 10, 50), text("Install the demo app", 80, 50, size=16),
                       text("1.", 120, 60), text("Open the store and search for the demo", 120, 80),
                       text("app by name.", 133, 80), text("2.", 160, 60), text("Install it.", 160, 80),
                       text("Problem", 200, 90, bold=True), text("Fix", 200, 330, bold=True),
                       text("Install fails", 220, 50), text("Free some space", 220, 300),
                       text("Page 1 of 2", 780, 270)]),
                 page([text("Demo Corp handbook", 10, 50), text("Then restart the", 80, 50), text("computer.", 93, 50),
                       text("Page 2 of 2", 780, 270)])]
        blocks, notes, removed = read_pdf.layout(pages)
        kinds = [(b["kind"], b.get("text") or b.get("rows")) for b in blocks]
        self.assertEqual(kinds, [("heading", "Install the demo app"),
                                 ("item", "Open the store and search for the demo app by name."), ("item", "Install it."),
                                 ("table", [["Problem", "Fix"], ["Install fails", "Free some space"]]),
                                 ("para", "Then restart the computer.")])
        self.assertEqual(removed, ["Demo Corp handbook", "Page 1 of 2", "Page 2 of 2"])

    @unittest.skipUnless(OFFICE, "needs libreoffice and poppler")
    def test_pdf_and_word_give_the_same_page(self):
        import base64
        data = "data:image/png;base64," + base64.b64encode(png((120, 30, 30))).decode()
        html = (f"<h1>Set up the demo phone</h1><p>This sets up a demo desk phone for a new starter.</p><h2>Steps</h2>"
                f"<ol><li>Plug in the phone.<br><img src='{data}'></li><li>Sign in with your badge number.</li></ol>"
                "<p>Afterwards, call the help desk to confirm it works.</p><h2>Troubleshooting</h2>"
                "<table border='1' width='100%'><tr><th>Problem</th><th>Fix</th></tr><tr><td>No dial tone</td><td>Check the cable</td></tr></table>")
        with open(self.path("phone.html"), "w") as f:
            f.write(f"<html><body>{html}</body></html>")
        for fmt in ("docx:MS Word 2007 XML", "pdf"):
            subprocess.run(["libreoffice", "--headless", "--infilter=HTML (StarWriter)", "--convert-to", fmt,
                            "--outdir", self.path("raw"), self.path("phone.html")], check=True, capture_output=True)
        self.assertTrue(self.ingest("phone.docx", "phone.pdf"), self.said)

        def shape(page):
            body = page.split("\n---\n", 1)[1]
            body = re.sub(r"\s*<!--src:[^>]*-->", "", re.sub(r"\]\([^)]*\)", "]()", body))
            return re.sub(r"raw/phone\.\w+", "SOURCE", re.sub(r"\n{2,}", "\n", body))
        self.assertEqual(shape(self.page_for("phone.docx")), shape(self.page_for("phone.pdf")))

    @unittest.skipUnless(OFFICE, "needs libreoffice and poppler")
    def test_scanned_pdf_is_refused(self):
        import base64
        data = "data:image/png;base64," + base64.b64encode(png((0, 0, 0))).decode()
        with open(self.path("scan.html"), "w") as f:
            f.write(f"<html><body><img src='{data}' width='700' height='900'></body></html>")
        subprocess.run(["libreoffice", "--headless", "--infilter=HTML (StarWriter)", "--convert-to", "pdf",
                        "--outdir", self.path("raw"), self.path("scan.html")], check=True, capture_output=True)
        self.assertFalse(self.ingest("scan.pdf"))
        self.assertTrue(any("scanned" in s or "no content" in s for s in self.said), self.said)

    # ---------------------------------------------------------------- the order check

    def test_check_catches_changes(self):
        self.word_document()
        self.ingest("IT/printer.docx")
        page = self.path("wiki", "IT", "connect-the-demo-printer.md")
        good = self.read(page)
        manifest, _ = self.wiki.read("raw/IT/printer.docx")

        def broken(change):
            with open(page, "w") as f:
                f.write(change(good))
            return not self.wiki.check("raw/IT/printer.docx", manifest, page)
        lines = good.split("\n")
        a = next(i for i, l in enumerate(lines) if l.startswith("1. Open"))
        b = next(i for i, l in enumerate(lines) if l.startswith("2. Select"))
        self.assertTrue(broken(lambda t: "\n".join(lines[:a] + [lines[b]] + lines[a + 1:b] + [lines[a]] + lines[b + 1:])), "swapped steps")
        self.assertTrue(broken(lambda t: t.replace(lines[b] + "\n", "")), "missing step")
        self.assertTrue(broken(lambda t: re.sub(r"\n\s*!\[Screen img1\]\([^)]*\)", "", t)), "missing picture")
        image = next(l for l in lines if "Screen img0" in l)
        self.assertTrue(broken(lambda t: t.replace(image, "").replace("## Related", image.strip() + "\n\n## Related")), "picture moved")
        self.assertTrue(broken(lambda t: t.replace("Select Add device.", "Do the thing.")), "wording replaced")
        self.assertFalse(broken(lambda t: t), "the untouched page passes")


    def test_reset_keeps_raw_and_rebuilds_the_same(self):
        self.word_document()
        self.ingest("IT/printer.docx")
        page = self.read("wiki", "IT", "connect-the-demo-printer.md")
        open(self.path("labels.csv"), "w").close()
        self.assertEqual(self.wiki.reset(True), 0)
        self.assertTrue(os.path.isfile(self.path("raw", "IT", "printer.docx")), "raw/ is never touched")
        self.assertTrue(os.path.isfile(self.path("labels.csv")), "labels are kept")
        self.assertFalse(os.path.exists(self.path("wiki", "IT")))
        self.assertFalse(os.path.exists(self.path("outputs", "assets")))
        self.wiki.ingest(["raw/IT/printer.docx"], self.wiki.load_state())
        self.assertEqual(page, self.read("wiki", "IT", "connect-the-demo-printer.md"))


if __name__ == "__main__":
    unittest.main()
