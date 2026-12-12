#!/usr/bin/env python3
"""Mechanical lint for the wiki. No model, no dependencies.

Checks: broken [[wikilinks]], orphan pages, pages missing from wiki/index.md, broken asset links,
raw/ sources never ingested, files the engine cannot read, and template conformance (frontmatter keys, a known type, required
sections in order), using whatever templates are in templates/.

Usage:
  python3 scripts/wikilint.py            # print the report
  python3 scripts/wikilint.py --log      # also append a summary to wiki/log.md
  python3 scripts/wikilint.py --save     # also save the report to outputs/
Exit code is 1 when there are broken links or broken assets, so CI can flag it.
"""
import datetime, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI, RAW, OUT, TPL = (os.path.join(ROOT, d) for d in ("wiki", "raw", "outputs", "templates"))
FRONT_KEYS = ["title", "type", "tags", "sources", "date_ingested", "updated"]


def templates():
    """type -> (all headings in order, required headings), read from templates/*.md."""
    out = {}
    if not os.path.isdir(TPL):
        return out
    for f in sorted(os.listdir(TPL)):
        if not f.endswith(".md") or f.lower() == "readme.md":
            continue
        lines = open(os.path.join(TPL, f), encoding="utf-8").read().splitlines()
        heads, req = [], []
        for i, l in enumerate(lines):
            if l.startswith("## "):
                h = l[3:].strip(); heads.append(h)
                nxt = next((x.strip() for x in lines[i + 1:] if x.strip()), "")
                if nxt == "<!-- required -->":
                    req.append(h)
        out[os.path.splitext(f)[0].lower()] = (heads, req)
    return out


def frontmatter(text):
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    return {m.group(1).lower(): m.group(2).strip() for m in re.finditer(r"^([A-Za-z_]+):\s*(.*)$", text[3:end], re.M)}
SPECIAL = {"index", "log"}
WIKILINK = re.compile(r"!?\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
MDLINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def pages():
    out = {}
    for dp, _, fs in os.walk(WIKI):
        for f in fs:
            if f.endswith(".md"):
                out[os.path.splitext(f)[0].lower()] = os.path.join(dp, f)
    return out


def raw_files():
    out = []
    for dp, _, fs in os.walk(RAW):
        for f in fs:
            if not f.startswith("."):
                out.append(os.path.relpath(os.path.join(dp, f), RAW))
    return out


def main():
    P = pages(); raws = raw_files(); rawnames = {os.path.basename(r).lower() for r in raws}
    broken, assets, nofront, inbound = [], [], [], {k: 0 for k in P}
    T = templates(); drift = []
    index = open(P["index"]).read().lower() if "index" in P else ""
    log = open(P["log"]).read().lower() if "log" in P else ""
    for name, path in P.items():
        full = open(path, encoding="utf-8").read()
        if name not in SPECIAL:
            fm = frontmatter(full)
            if fm is None:
                nofront.append(name)
            elif T:
                problems = []
                missing = [k for k in FRONT_KEYS if k not in fm]
                if missing:
                    problems.append("frontmatter missing " + ", ".join(missing))
                ptype = fm.get("type", "").strip("'\"").lower()
                if ptype not in T:
                    problems.append(f"unknown type '{ptype or '-'}' (templates: {', '.join(T)})")
                else:
                    heads, req = T[ptype]
                    low = [l[3:].strip().lower() for l in full.splitlines() if l.startswith("## ")]
                    gone = [h for h in req if h.lower() not in low]
                    if gone:
                        problems.append("missing sections: " + ", ".join(gone))
                    order = [h.lower() for h in heads]
                    known = [order.index(h) for h in low if h in order]
                    if known != sorted(known):
                        problems.append("sections out of template order")
                if "<!-- required -->" in full or re.search(r"^title:\s*Page Title\s*$", full, re.M):
                    problems.append("template placeholders left in")
                if problems:
                    drift.append((name, "; ".join(problems)))
        text = re.sub(r"```.*?```", "", full, flags=re.S)  # skip code blocks
        text = re.sub(r"`[^`\n]*`", "", text)               # and inline code
        for m in WIKILINK.finditer(text):
            target = m.group(1).strip()
            key = os.path.splitext(target)[0].lower()
            if key in P:
                if key != name: inbound[key] += 1
            elif os.path.basename(target).lower() in rawnames:
                pass  # ![[asset.png]] embed of a raw file
            else:
                broken.append((name, target))
        for m in MDLINK.finditer(text):
            href = urllib.parse.unquote(m.group(1))
            if re.match(r"^[a-z]+:", href) or href.startswith("#"):
                continue
            target = os.path.normpath(os.path.join(os.path.dirname(path), href.split("#")[0]))
            if not os.path.exists(target):
                assets.append((name, href))
            elif target.startswith(WIKI) and target.endswith(".md"):
                k = os.path.splitext(os.path.basename(target))[0].lower()
                if k in inbound and k != name: inbound[k] += 1
    content = [k for k in P if k not in SPECIAL]
    orphans = sorted(k for k in content if inbound[k] == 0)
    unindexed = sorted(k for k in content if not re.search(r"[(/]" + re.escape(urllib.parse.quote(os.path.basename(P[k])).lower()) + r"\)", index) and f"[[{k}]]" not in index)
    supported = (".docx", ".pdf", ".md", ".markdown")
    images = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".svg", ".webp", ".emf", ".wmf"}
    sources = [r for r in raws if r.lower().endswith(supported) and not r.replace("\\", "/").startswith("assets/")]
    unread = sorted(r for r in raws if not r.lower().endswith(supported) and os.path.splitext(r)[1].lower() not in images
                    and not os.path.basename(r).startswith("~$"))
    state = os.path.join(ROOT, ".wiki-state.json")
    if os.path.isfile(state):
        import json
        with open(state, encoding="utf-8") as f:
            done = json.load(f).get("ingested", {})
        pending = sorted(r for r in sources if "raw/" + r.replace("\\", "/") not in done)
    else:
        pending = sorted(r for r in sources if os.path.basename(r).lower() not in log)

    stale = []
    for name, path in P.items():
        if name in SPECIAL:
            continue
        found = re.search(r"^sources:\s*(.*)$", open(path, encoding="utf-8").read(3000), re.M)
        for src in re.findall(r"raw/[^\"',\]]+", found.group(1) if found else ""):
            if not os.path.isfile(os.path.join(ROOT, src.strip())):
                stale.append((name, src.strip()))
    today = datetime.date.today().isoformat()
    lines = [f"# Wiki lint report {today}", "",
             f"Pages: {len(content)} · raw files: {len(raws)} · raw sources not ingested: {len(pending)}", ""]
    def section(title, items, fmt):
        lines.append(f"## {title} ({len(items)})")
        lines.extend(fmt(i) for i in items) if items else lines.append("- none")
        lines.append("")
    section("Broken wikilinks", broken, lambda i: f"- [[{i[0]}]] links to missing [[{i[1]}]]")
    section("Broken asset or file links", assets, lambda i: f"- [[{i[0]}]] points to missing `{i[1]}`")
    section("Orphan pages (no inbound links)", orphans, lambda i: f"- [[{i}]]")
    section("Pages missing from index.md", unindexed, lambda i: f"- [[{i}]]")
    section("Pages without frontmatter", nofront, lambda i: f"- [[{i}]]")
    section("Pages off their template", drift, lambda i: f"- [[{i[0]}]]: {i[1]}")
    section("Raw sources not ingested yet", pending, lambda i: f"- raw/{i}")
    section("Pages whose document is gone (delete them, or put the document back)", stale, lambda i: f"- [[{i[0]}]]: {i[1]}")
    section("Files the engine does not read (save as .docx, .pdf or .md)", unread, lambda i: f"- raw/{i}")
    report = "\n".join(lines)
    print(report)

    if "--save" in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, f"{today}-lint-report.md"), "w").write(report + "\n")
    if "--log" in sys.argv and "log" in P:
        with open(P["log"], "a") as f:
            f.write(f"\n## [{today}] lint | scheduled\n- broken links: {len(broken)}, broken assets: {len(assets)}, "
                    f"orphans: {len(orphans)}, unindexed: {len(unindexed)}, no frontmatter: {len(nofront)}, off template: {len(drift)}, "
                    f"not ingested: {len(pending)}, document gone: {len(stale)}\n")
    return 1 if broken or assets else 0


if __name__ == "__main__":
    sys.exit(main())
