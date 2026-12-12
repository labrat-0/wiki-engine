"""Build a wiki page from a document's blocks: the same document always gives the same page.

Nothing is reworded, moved or left out except header lines and separators (listed in the log).
Source headings that match the page template become its sections; every other heading stays
where it is. Pages are written to wiki/<Department>/<Section>/, mirroring raw/, with names that
are unique across the whole wiki (so citations stay clear in a flat search index).
"""
import datetime, json, os, re, urllib.parse

import info
import rules
from sources import plain

GENERATOR = "wiki-engine build"


def norm(text):
    return re.sub(r"\W+", " ", plain(text).lower()).strip()


def bare(text):
    return re.sub(r"[\[\]]", "", text)


def link(path, from_dir):
    return urllib.parse.quote(os.path.relpath(path, from_dir).replace(os.sep, "/"))


def escape(text):
    """Source text must not turn into page structure or a marker."""
    text = text.replace("<!--", "&lt;!--")
    return "\\" + text if re.match(r"^(#|>|\||[-+*]\s|\d+[.)]\s|`{3}|~{3})", text) else text


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", plain(text).lower()).strip("-")[:70].strip("-") or "page"


def all_pages(wiki):
    """Every page under wiki/ except index.md and log.md."""
    out = []
    for dp, dirs, files in os.walk(wiki):
        dirs.sort()
        out += [os.path.join(dp, f) for f in sorted(files) if f.endswith(".md") and not (dp == wiki and f in ("index.md", "log.md"))]
    return out


def place(wiki, source, values):
    """Where this document's page goes, and the old page to replace (if any)."""
    folder = os.path.join(wiki, *[p for p in (values["department"], *values["section"].split("/")) if p])
    old, taken = None, set()
    for path in all_pages(wiki):
        with open(path, encoding="utf-8") as f:
            head = f.read(3000)
        if f"generator: {GENERATOR}" in head and f"sources: {json.dumps([source])}" in head:
            old = path
        else:
            taken.add(os.path.basename(path)[:-3])
    if old and os.path.dirname(old) == folder:
        return old, old
    base = slug(values["title"])
    name = base if base not in taken | {"index", "log"} else f"{base}-{slug(values['department'] or 'page')}"
    n = 1
    while name in taken | {"index", "log"}:
        n += 1
        name = f"{base}-{n}"
    return os.path.join(folder, name + ".md"), old


def render(manifest, root, page_dir, blocks, kind):
    """The page body, in block order, under the template's sections."""
    key = manifest["key"]
    heads, required = info.sections(root, kind)
    names = {h.lower(): h for h in heads}
    names.update({a: h for a, h in rules.SECTION_ALIASES.items() if h in heads})
    main = "Steps" if "Steps" in heads and kind == "process" else (required[0] if required else heads[0] if heads else None)
    has_steps = any(b["kind"] == "item" for b in blocks)
    levels = sorted({b["level"] for b in blocks if b["kind"] == "heading"})
    parts = {None: []}      # section name -> its lines; None is the text before the first section
    current, last, prev = None, -1, None
    stack = []              # open list items: (level, column their text starts at)

    for b in blocks:
        k = b["kind"]
        if k == "meta":
            continue
        mark = f"<!--src:{key}:{b['n']}-->"
        if k == "heading":
            name = names.get(norm(b["text"]))
            if name and heads.index(name) > last:  # a template section, in template order
                current, last = name, heads.index(name)
                parts[name], prev = [mark], k
                stack.clear()
                continue
        if current is None and main and (kind != "process" or k == "item" or not has_steps):
            current, last = main, heads.index(main)
            parts[main] = []
            stack.clear()
        out = parts[current]
        under = bool(b.get("under")) and bool(stack)
        indent = " " * stack[-1][1] if under else ""
        if k in ("heading", "table") or (k in ("para", "image", "code") and not under):
            stack.clear()
        if k == "heading":
            out += ["", "#" * min(3 + levels.index(b["level"]), 6) + " " + escape(b["text"]), mark, ""]
        elif k == "para":
            quote = "> " if b.get("quote") else ""
            text = ("  \n" + indent + quote).join(escape(line) for line in b["text"].split("\n"))
            out += ["", f"{indent}{quote}{text} {mark}", ""]
        elif k == "item":
            while stack and stack[-1][0] >= b["level"]:
                stack.pop()
            lead = stack[-1][1] if stack else 0
            bullet = f"{b['number']}." if b.get("ordered") and b.get("number") is not None else "-"
            column = lead + len(bullet) + 1
            text = b["text"].replace("<!--", "&lt;!--").split("\n")
            lines = [" " * lead + f"{bullet} {text[0]}"] + [" " * column + t for t in text[1:]]
            lines[-1] += f" {mark}"
            out += ([] if prev == "item" else [""]) + lines
            stack.append((b["level"], column))
        elif k == "image":
            src = b["src"] if re.match(r"^https?:", b["src"]) else link(os.path.join(root, b["src"]), page_dir)
            alt = " ".join(bare(b.get("alt") or "").split()) or "Picture from the source document"
            out += ["", f"{indent}![{alt}]({src})", ""]
        elif k == "table":
            width = max(len(r) for r in b["rows"])

            def row(r):
                return "| " + " | ".join(c.replace("|", "\\|") for c in r + [""] * (width - len(r))) + " |"
            out += ["", row(b["rows"][0]), "|" + "---|" * width] + [row(r) for r in b["rows"][1:]] + [mark, ""]
        elif k == "code":
            fence = "`" * max(3, 1 + max((len(m) for m in re.findall(r"`+", b["text"])), default=0))
            out += ["", indent + fence + b.get("lang", "")] + [indent + line if line else "" for line in b["text"].split("\n")]
            out += [indent + fence, indent + mark, ""]
        prev = k
    body = parts[None]
    for h in heads:
        if h in parts:
            body += ["", f"## {h}"] + parts[h]
        elif h in required:
            body += ["", f"## {h}", "", "Not stated in the source document."]
    return body


def build_page(manifest, root):
    """Write the page. Returns its path."""
    values, source, key = manifest["info"], manifest["source"], manifest["key"]
    wiki = os.path.join(root, "wiki")
    content = [b for b in manifest["blocks"] if b["kind"] != "meta"]
    used, title_mark, summary_mark = set(), "", ""
    title, summary = values["title"], values.get("summary", "")
    if content and content[0]["kind"] in ("heading", "para") and norm(content[0]["text"]) == norm(title):
        used.add(content[0]["n"])  # the document's own title line
        title_mark = f"<!--src:{key}:{content[0]['n']}-->"
    rest = [b for b in content if b["n"] not in used]
    if rest and summary and rest[0]["kind"] == "para" and norm(rest[0]["text"]) == norm(summary):
        used.add(rest[0]["n"])  # the document's own opening sentence is the summary
        summary_mark = f" <!--src:{key}:{rest[0]['n']}-->"
        summary = rest[0]["text"]
    path, old = place(wiki, source, values)
    found = None
    if old:
        with open(old, encoding="utf-8") as f:
            found = re.search(r"^date_ingested:\s*(\S+)", f.read(3000), re.M)
    blocks = [b for b in manifest["blocks"] if b["n"] not in used]
    body = render(manifest, root, os.path.dirname(path), blocks, values["type"])
    today = datetime.date.today().isoformat()
    department, section = values["department"], values["section"]
    tags = list(values["tags"])
    for label in (section.split("/")[-1] if section else "", department):
        if label and label.lower() not in (t.lower() for t in tags):
            tags.insert(0, label)
    head = ["---", f"title: {json.dumps(title, ensure_ascii=False)}", f"type: {values['type']}",
            f"summary: {json.dumps(plain(summary), ensure_ascii=False)}",
            f"department: {json.dumps(department, ensure_ascii=False)}", f"section: {json.dumps(section, ensure_ascii=False)}",
            f"tags: {json.dumps(tags, ensure_ascii=False)}", f"sources: {json.dumps([source])}",
            f"date_ingested: {found.group(1) if found else today}", f"updated: {today}", f"generator: {GENERATOR}", "---"]
    who = " / ".join(p for p in (department, section) if p)
    page = "\n".join(head + ["", f"# {escape(title)}"] + ([title_mark] if title_mark else []) + [
        "", "## Summary", "", (escape(summary) + summary_mark) if summary else "No summary given.", *body,
        "", "## Related", "", "- None yet.", "", "## Sources", "", f"- {source}"]
        + ([f"- Department: {escape(who)}"] if who else []) + [""])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(re.sub(r"\n{3,}", "\n\n", page))
    if old and old != path:
        os.remove(old)  # the document moved to another department or section
    return path


def page_info(path):
    """The front matter of a page as a dict, and the page text."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"\A---\s*\n(.*?)\n---", text, re.S)
    out = {"title": "", "type": "", "summary": "", "department": "", "section": "", "tags": [], "sources": [], "generator": ""}
    for line in (m.group(1).splitlines() if m else []):
        k, _, v = line.partition(":")
        k, v = k.strip().lower(), v.strip()
        if k in out:
            try:
                out[k] = json.loads(v)
            except ValueError:
                out[k] = [t.strip().strip("'\"") for t in v.strip("[]").split(",") if t.strip()] if k in ("tags", "sources") else v.strip("'\"")
    return out, text


def refresh(root):
    """Rebuild wiki/index.md (by department, then section) and the Related lists of built pages."""
    wiki = os.path.join(root, "wiki")
    pages = {path: page_info(path) for path in all_pages(wiki)}
    groups = {}
    for path, (p, _) in pages.items():
        groups.setdefault(p["department"] or "No department", {}).setdefault(p["section"], []).append((p, path))
    order = list(rules.TYPE_NAMES)
    lines = ["# Wiki Index", "", "Built by wiki.py from each page's front matter, by department and section. Do not edit it by hand.", ""]
    for dept in sorted(groups, key=lambda d: (d == "No department", d.lower())):
        lines += [f"## {dept}", ""]
        for section in sorted(groups[dept], key=str.lower):
            if section:
                lines += [f"### {section}", ""]
            for p, path in sorted(groups[dept][section], key=lambda x: (order.index(x[0]["type"]) if x[0]["type"] in order else 99, x[0]["title"].lower())):
                lines.append(f"- [{bare(p['title'] or os.path.basename(path))}]({link(path, wiki)}) ({p['type'] or 'page'})"
                             + (f" - {p['summary']}" if p["summary"] else ""))
            lines.append("")
    if not pages:
        lines.append("No source documents have been ingested yet.")
    write_if_changed(os.path.join(wiki, "index.md"), "\n".join(lines).rstrip() + "\n")
    for path, (p, text) in pages.items():
        if p["generator"] != GENERATOR:
            continue
        own = {t.lower() for t in p["tags"]} - {p["department"].lower(), p["section"].split("/")[-1].lower()}
        scored = []
        for other, (o, _) in pages.items():
            shared = own & {t.lower() for t in o["tags"]}
            if other != path and shared:
                scored.append((-len(shared), o["department"] != p["department"], o["title"].lower(), other, o["title"]))
        related = [f"- [{bare(t)}]({link(other, os.path.dirname(path))})" for *_, other, t in sorted(scored)[:8]] or ["- None yet."]
        new = re.sub(r"(\n## Related\n\n)(.*?)(\n\n## Sources\n)", lambda m: m.group(1) + "\n".join(related) + m.group(3), text, count=1, flags=re.S)
        write_if_changed(path, new)


def write_if_changed(path, text):
    old = None
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    if old != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


def record(root, source, page, values, doc):
    """The log entry for one ingest: what was made, guessed and left out."""
    rel = os.path.relpath(page, os.path.join(root, "wiki")).replace(os.sep, "/")
    lines = [f"\n## [{datetime.date.today().isoformat()}] ingest | {source}", f"- page: [{bare(values['title'])}]({urllib.parse.quote(rel)})"]
    if values.get("guessed"):
        lines.append(f"- guessed: {', '.join(values['guessed'])} (set them in labels.csv)")
    if not values["department"]:
        lines.append("- no department: put the file in raw/<Department>/")
    if doc["removed"]:
        lines.append("- left out as header lines: " + "; ".join(f"'{t[:60]}'" for t in doc["removed"][:12]))
    lines += [f"- check: {n}" for n in doc["notes"]]
    with open(os.path.join(root, "wiki", "log.md"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
