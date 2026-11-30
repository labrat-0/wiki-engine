#!/usr/bin/env python3
"""Mechanical lint for the wiki. No model, no dependencies.

Checks: broken [[wikilinks]], orphan pages, pages missing from wiki/index.md,
pages without YAML frontmatter, broken asset links, and raw/ sources never ingested.

Usage:
  python3 scripts/wikilint.py            # print the report
  python3 scripts/wikilint.py --log      # also append a summary to wiki/log.md
  python3 scripts/wikilint.py --save     # also save the report to outputs/
Exit code is 1 when there are broken links or broken assets, so CI can flag it.
"""
import datetime, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI, RAW, OUT = (os.path.join(ROOT, d) for d in ("wiki", "raw", "outputs"))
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
    index = open(P["index"]).read().lower() if "index" in P else ""
    log = open(P["log"]).read().lower() if "log" in P else ""
    for name, path in P.items():
        text = open(path, encoding="utf-8").read()
        text = re.sub(r"```.*?```", "", text, flags=re.S)  # skip code blocks
        text = re.sub(r"`[^`\n]*`", "", text)               # and inline code
        if name not in SPECIAL and not text.startswith("---"):
            nofront.append(name)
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
    unindexed = sorted(k for k in content if f"({os.path.basename(P[k]).lower()})" not in index and f"[[{k}]]" not in index)
    exts = (".md", ".markdown", ".txt", ".pdf", ".docx", ".html", ".htm", ".csv", ".json", ".rtf", ".pptx", ".xlsx")
    sources = [r for r in raws if r.lower().endswith(exts) and not r.replace("\\", "/").startswith("assets/")]
    pending = sorted(r for r in sources if os.path.splitext(os.path.basename(r))[0].lower() not in log and os.path.basename(r).lower() not in log)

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
    section("Raw sources not ingested yet", pending, lambda i: f"- raw/{i}")
    report = "\n".join(lines)
    print(report)

    if "--save" in sys.argv:
        os.makedirs(OUT, exist_ok=True)
        open(os.path.join(OUT, f"{today}-lint-report.md"), "w").write(report + "\n")
    if "--log" in sys.argv and "log" in P:
        with open(P["log"], "a") as f:
            f.write(f"\n## [{today}] lint | scheduled\n- broken links: {len(broken)}, broken assets: {len(assets)}, "
                    f"orphans: {len(orphans)}, unindexed: {len(unindexed)}, no frontmatter: {len(nofront)}, "
                    f"not ingested: {len(pending)}\n")
    return 1 if broken or assets else 0


if __name__ == "__main__":
    sys.exit(main())
