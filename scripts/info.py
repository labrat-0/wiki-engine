"""What a page is: its title, type, summary, department, section and tags.

The department and section come from the folders:  raw/<Department>/<Section>/document.docx
The others come from the first of these that has them:
  1. a Markdown file's front matter (title:, type:, summary:, tags:)
  2. labels.csv, the label sheet (start it with `python3 wiki.py labels`, edit it in Excel)
  3. a guess from the content. The log says which values were guessed.
"""
import csv, os, re

from sources import Gap, guess

FIELDS = ("title", "type", "summary", "tags")
SHEET = "labels.csv"


def kinds(root):
    """The page types: one per file in templates/."""
    return sorted(n[:-3] for n in os.listdir(os.path.join(root, "templates")) if n.endswith(".md") and n.lower() != "readme.md")


def sections(root, kind):
    """(the template's sections between Summary and Related, the required ones)."""
    with open(os.path.join(root, "templates", kind + ".md"), encoding="utf-8") as f:
        text = f.read()
    own = {"Summary", "Related", "Sources"}
    heads = [h for h in re.findall(r"^## (.+)$", text, re.M) if h not in own]
    required = [h for h in re.findall(r"^## (.+)\n\s*<!-- required -->", text, re.M) if h not in own]
    return heads, required


def kind_from_headings(root, blocks):
    """The page type whose required sections all appear as headings, such as Scope and Rules for a policy.
    A document written on one of the Word templates is recognized this way."""
    from sources import plain
    found = {plain(b["text"]).rstrip(":").lower() for b in blocks if b["kind"] == "heading"}
    matches = []
    for kind in kinds(root):
        heads, required = sections(root, kind)
        if required and all(h.lower() in found for h in required):
            matches.append((len(required), sum(h.lower() in found for h in heads), kind))
    return max(matches)[2] if matches else None


def folders(rel):
    """raw/Technology/Email/doc.docx -> ("Technology", "Email"); raw/Technology/doc.docx -> ("Technology", ""); raw/doc.docx -> ("", "")."""
    parts = rel.replace("\\", "/").split("/")[1:-1]
    return (parts[0] if parts else ""), "/".join(parts[1:])


def load_sheet(root):
    path = os.path.join(root, SHEET)
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["file"].strip().replace("\\", "/"): r for r in csv.DictReader(f) if r.get("file")}


def save_sheet(root, rows):
    with open(os.path.join(root, SHEET), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=("file",) + FIELDS, extrasaction="ignore")
        w.writeheader()
        for name in sorted(rows):
            w.writerow(dict(rows[name], file=name))


def resolve(root, rel, doc, row, require=False):
    """The final labels for one source, and which of them were only guessed."""
    front = {k: v for k, v in (doc["front"] or {}).items() if k in FIELDS and v}
    sheet = {k: v.strip() for k, v in (row or {}).items() if k in FIELDS and v and v.strip()}
    guessed_values = guess(doc["blocks"], rel)
    by_headings = kind_from_headings(root, doc["blocks"])
    if by_headings:
        guessed_values["type"] = by_headings
    values = {**guessed_values, **sheet, **front}
    values = {k: " ".join(str(v).split()) for k, v in values.items() if v}
    values["department"], values["section"] = folders(rel)
    values["type"] = values.get("type", "topic").lower()
    if values["type"] not in kinds(root):
        raise Gap(f"type '{values['type']}' must be one of: {', '.join(kinds(root))}")
    guessed = [k for k in ("title", "type", "summary") if k not in front and k not in sheet and k in values]
    if require and (guessed or not values["department"]):
        raise Gap("labels missing (" + ", ".join(guessed + ([] if values["department"] else ["department folder"]))
                  + "): add them to labels.csv and put the file in raw/<Department>/")
    values["tags"] = [t.strip() for t in values.get("tags", "").split(",") if t.strip()]
    values["guessed"] = guessed
    return values
