#!/usr/bin/env python3
"""Mechanical lint for the wiki. No model, no dependencies.

Checks: broken [[wikilinks]], orphan pages, pages missing from wiki/index.md, broken asset links,
raw/ sources never ingested, files the engine cannot read, and template conformance (frontmatter keys, a known type, required
sections in order), using whatever templates are in templates/. Also lists pages that may cover the same thing (so their
steps or rules may disagree), documents whose header dates are old, and questions the wiki could not answer (from wiki/log.md).
Nothing is changed: a person decides.

Usage:
  python3 scripts/wikilint.py            # print the report
  python3 scripts/wikilint.py --log      # also append a summary to wiki/log.md
  python3 scripts/wikilint.py --save     # also save the report to outputs/
Exit code is 1 when there are broken links or broken assets, so CI can flag it.
"""
import datetime, json, os, re, sys, urllib.parse

import rules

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


MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}


def dates(text):
    """Dates written in a header line, such as 2023-05-01, March 3, 2022, 3 March 2022 or 03/05/2022 (year only)."""
    out = []
    for y, m, d in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text):
        out.append((int(y), int(m), int(d)))
    for mon, d, y in re.findall(r"\b([a-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b", text, re.I):
        if mon.lower() in MONTHS:
            out.append((int(y), MONTHS[mon.lower()], int(d)))
    for d, mon, y in re.findall(r"\b(\d{1,2})\s+([a-z]{3})[a-z]*\.?,?\s+(\d{4})\b", text, re.I):
        if mon.lower() in MONTHS:
            out.append((int(y), MONTHS[mon.lower()], int(d)))
    for y in re.findall(r"\b\d{1,2}[/.]\d{1,2}[/.](\d{4})\b", text):
        out.append((int(y), 12, 31))  # day and month order is unclear: count it as the end of that year
    good = []
    for y, m, d in out:
        try:
            good.append(datetime.date(y, m, d))
        except ValueError:
            pass
    return good


def log_entries(log):
    """(kind, title, lines) for each ## [date] entry in wiki/log.md, oldest first."""
    out = []
    for block in re.split(r"\n(?=## \[)", log):
        m = re.match(r"## \[[^\]]*\]\s*(\w+)(?:\s*\|\s*(.*))?", block)
        if m:
            out.append((m.group(1).lower(), (m.group(2) or "").strip(), block.splitlines()[1:]))
    return out


def words(title):
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in rules.TITLE_STOPWORDS and len(w) > 1}


def similar_pages(P):
    """Pairs of pages of the same type whose titles or tags overlap: they may cover the same thing."""
    info = []
    for name, path in sorted(P.items()):
        if name in SPECIAL:
            continue
        fm = frontmatter(open(path, encoding="utf-8").read(3000)) or {}
        def value(k):
            try:
                return json.loads(fm.get(k, '""'))
            except ValueError:
                return fm.get(k, "").strip("'\"")
        tags = value("tags")
        tags = tags if isinstance(tags, list) else [t.strip(" '\"") for t in str(tags).strip("[]").split(",")]
        folders = {str(value("department")).lower(), str(value("section")).split("/")[-1].lower()}
        info.append((name, str(value("type")).lower(), words(str(value("title"))),
                     {str(t).lower() for t in tags if str(t).strip()} - folders))
    out = []
    for i, (a, ta, wa, ga) in enumerate(info):
        for b, tb, wb, gb in info[i + 1:]:
            if ta != tb:
                continue
            why = []
            if len(wa) > 1 and len(wb) > 1 and len(wa & wb) / len(wa | wb) >= rules.SIMILAR_TITLE:
                why.append("similar titles")
            shared = sorted(ga & gb)
            if len(shared) >= rules.SIMILAR_TAGS:
                why.append("share tags " + ", ".join(shared))
            if why:
                out.append((a, b, "; ".join(why)))
    return out


def old_documents(entries, today):
    """Documents whose newest header date (from their latest ingest in the log) is older than rules.OLD_AFTER_DAYS."""
    latest = {}
    for kind, source, lines in entries:
        if kind == "ingest" and source:
            latest[source] = lines
    out = []
    for source, lines in sorted(latest.items()):
        if not os.path.isfile(os.path.join(ROOT, source)):
            continue
        header = " ".join(l for l in lines if l.startswith("- left out as header lines:"))
        found = [d for d in dates(header) if d <= today]
        if found and (today - max(found)).days > rules.OLD_AFTER_DAYS:
            out.append((source, max(found).isoformat()))
    return out


def unanswered(entries):
    """Questions logged with `python3 wiki.py asked` that the wiki did not cover."""
    return [title for kind, title, lines in entries if kind == "query" and any(l.startswith("- not covered") for l in lines)]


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
    entries = log_entries(open(P["log"], encoding="utf-8").read()) if "log" in P else []
    similar = similar_pages(P)
    old = old_documents(entries, datetime.date.today())
    gaps = unanswered(entries)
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
    section("Pages that may cover the same thing (check their steps and rules agree)", similar,
            lambda i: f"- [[{i[0]}]] and [[{i[1]}]]: {i[2]}")
    section(f"Documents that may be out of date (newest date over {rules.OLD_AFTER_DAYS} days ago)", old,
            lambda i: f"- {i[0]}: dated {i[1]}")
    section("Questions the wiki could not answer", gaps, lambda i: f"- {i}")
    report = "\n".join(lines)
    print(report)

    if "--save" in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, f"{today}-lint-report.md"), "w").write(report + "\n")
    if "--log" in sys.argv and "log" in P:
        with open(P["log"], "a") as f:
            f.write(f"\n## [{today}] lint | scheduled\n- broken links: {len(broken)}, broken assets: {len(assets)}, "
                    f"orphans: {len(orphans)}, unindexed: {len(unindexed)}, no frontmatter: {len(nofront)}, off template: {len(drift)}, "
                    f"not ingested: {len(pending)}, document gone: {len(stale)}, "
                    f"may overlap: {len(similar)}, out of date: {len(old)}, unanswered: {len(gaps)}\n")
    return 1 if broken or assets else 0


if __name__ == "__main__":
    sys.exit(main())
