#!/usr/bin/env python3
"""Export the wiki as plain Markdown that any reader can open: Notion, GitHub, SharePoint, VS Code.

Obsidian understands [[wikilinks]] and ![[image.png]] embeds; most other tools do not.
This copies wiki/ to export/<date>/, rewrites those into standard Markdown links,
copies every referenced image or file into export/<date>/assets/, and zips it.

Usage:
  python3 scripts/export.py            # export/<date>/ + export/wiki-<date>.zip
Notion: Settings → Import → Text & Markdown, then pick the zip (images come along).
"""
import datetime, os, re, shutil, urllib.parse, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI, RAW = os.path.join(ROOT, "wiki"), os.path.join(ROOT, "raw")
today = datetime.date.today().isoformat()
OUT = os.path.join(ROOT, "export", today)
ASSETS = os.path.join(OUT, "assets")

pages = {}
for dp, _, fs in os.walk(WIKI):
    for f in fs:
        if f.endswith(".md"):
            pages[os.path.splitext(f)[0].lower()] = os.path.join(dp, f)
raw_index = {}
for dp, _, fs in os.walk(RAW):
    for f in fs:
        raw_index.setdefault(f.lower(), os.path.join(dp, f))


def title_of(key):
    text = open(pages[key], encoding="utf-8").read()
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else key.replace("-", " ").title()


def copy_asset(src):
    os.makedirs(ASSETS, exist_ok=True)
    name = os.path.basename(src)
    shutil.copy2(src, os.path.join(ASSETS, name))
    return "assets/" + urllib.parse.quote(name)


def convert(path):
    text = open(path, encoding="utf-8").read()
    here = os.path.dirname(path)

    def embed(m):  # ![[file.png]] or ![[file.png|300]]
        target = m.group(1).split("|")[0].strip()
        src = raw_index.get(os.path.basename(target).lower())
        if src:
            return f"![{os.path.splitext(os.path.basename(target))[0]}]({copy_asset(src)})"
        key = os.path.splitext(target)[0].lower()
        return f"[{title_of(key)}]({key}.md)" if key in pages else m.group(0)

    def wikilink(m):  # [[page]], [[page|alias]], [[page#heading]]
        inner = m.group(1)
        target, _, alias = inner.partition("|")
        key = os.path.splitext(target.split("#")[0].strip())[0].lower()
        if key not in pages:
            return alias or target
        return f"[{alias or title_of(key)}]({key}.md)"

    def mdlink(m):  # ![alt](../raw/assets/x.png) -> assets/x.png
        bang, label, href = m.group(1), m.group(2), m.group(3)
        if re.match(r"^[a-z]+:", href) or href.startswith("#"):
            return m.group(0)
        if href.endswith(".md"):  # pages from department folders sit side by side in the export
            return f"{bang}[{label}]({os.path.basename(href)})"
        src = os.path.normpath(os.path.join(here, urllib.parse.unquote(href)))
        return f"{bang}[{label}]({copy_asset(src)})" if os.path.isfile(src) else m.group(0)

    text = re.sub(r"!\[\[([^\]]+)\]\]", embed, text)
    text = re.sub(r"\[\[([^\]]+)\]\]", wikilink, text)
    text = re.sub(r"(!?)\[([^\]]*)\]\(([^)\s]+)\)", mdlink, text)
    return text


shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
for key, path in pages.items():
    open(os.path.join(OUT, os.path.basename(path)), "w", encoding="utf-8").write(convert(path))
zpath = os.path.join(ROOT, "export", f"wiki-{today}.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, _, fs in os.walk(OUT):
        for f in fs:
            full = os.path.join(dp, f)
            z.write(full, os.path.relpath(full, OUT))
n_assets = len(os.listdir(ASSETS)) if os.path.isdir(ASSETS) else 0
print(f"exported {len(pages)} pages and {n_assets} assets to export/{today}/ and export/wiki-{today}.zip")
