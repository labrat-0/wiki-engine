#!/usr/bin/env python3
"""Wiki Engine: put Word, PDF and Markdown documents in raw/<Department>/ and the wiki builds itself.

  python3 wiki.py              # same as `watch`
  python3 wiki.py watch        # watch raw/, build new or changed documents, health check weekly
  python3 wiki.py ingest       # build everything new or changed once, then exit
  python3 wiki.py ingest "raw/HR/Leave request.docx"
  python3 wiki.py show "raw/HR/Leave request.docx"   # how the engine reads a document, block by block
  python3 wiki.py labels       # write labels.csv (title, type, summary, tags per file) to check in Excel
  python3 wiki.py lint         # health check
  python3 wiki.py asked "How do I reset my password?" outputs/2026-04-02-reset-password.md   # log an answered question
  python3 wiki.py export       # plain Markdown + pictures for Notion
  python3 wiki.py export --docx  # Word copies in wiki-docx/ for SharePoint and Copilot Studio
  python3 wiki.py status       # what is waiting, what cannot be read
  python3 wiki.py reset        # delete everything built from raw/ (asks first), then run ingest to rebuild
  python3 wiki.py doctor       # check the setup

How it works: docs/how-it-works.md. Rules you can adjust: scripts/rules.py.
Needs Python 3.8+, and pdftohtml (poppler-utils) for PDFs. No AI model is used to build pages.
"""
import datetime, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))
import build, info, order, rules, sources  # noqa: E402

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW, WIKI = os.path.join(ROOT, "raw"), os.path.join(ROOT, "wiki")
STATE = os.path.join(ROOT, ".wiki-state.json")  # which documents are built, and their fingerprints
LOCK = os.path.join(ROOT, ".wiki.lock")
POLL = int(os.environ.get("WIKI_POLL_SECONDS", "10"))
LINT_DAYS = int(os.environ.get("WIKI_LINT_DAYS", "7"))
REQUIRE_LABELS = os.environ.get("WIKI_REQUIRE_LABELS", "").strip() == "1"
CLEANUP = os.environ.get("WIKI_KEEP_HEADERS", "").strip() != "1"


def say(msg):
    print(f"[{datetime.datetime.now():%H:%M:%S}] {msg}", flush=True)


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"ingested": {}, "last_lint": ""}


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)


def files():
    """(documents the engine reads, other files it cannot), as raw/... paths."""
    ok, other = [], []
    for dp, dirs, fs in os.walk(RAW):
        dirs[:] = sorted(d for d in dirs if d != "assets" and not d.startswith("."))
        for f in sorted(fs):
            if f.startswith((".", "~$")):
                continue
            rel = os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/")
            ext = os.path.splitext(f)[1].lower()
            if ext in rules.SUPPORTED:
                ok.append(rel)
            elif ext not in rules.IMAGE_EXT:
                other.append(rel)
    return ok, other


def fingerprint(p, sheet=None):
    """The document's bytes plus its row in labels.csv: a change to either rebuilds the page."""
    h = hashlib.sha256()
    with open(os.path.join(ROOT, p), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    row = (sheet if sheet is not None else info.load_sheet(ROOT)).get(p)
    if row:
        h.update(json.dumps({k: row.get(k, "") for k in info.FIELDS}, sort_keys=True).encode())
    return h.hexdigest()


FAILED = {}  # path -> fingerprint of the version that was refused (not retried until it changes)


def pending(state):
    sheet = info.load_sheet(ROOT)
    out = []
    for p in files()[0]:
        now = fingerprint(p, sheet)
        if state["ingested"].get(p) != now and FAILED.get(p) != now:
            out.append(p)
    return out


def read(p):
    """Read a document into numbered blocks and decide its labels. Raises sources.Gap if it cannot be read completely."""
    doc = sources.read(ROOT, p, cleanup=CLEANUP)
    values = info.resolve(ROOT, p, doc, info.load_sheet(ROOT).get(p), REQUIRE_LABELS)
    for n, b in enumerate(doc["blocks"], 1):
        b["n"] = n
    manifest = {"source": p, "key": fingerprint(p)[:8], "blocks": doc["blocks"], "info": values}
    return manifest, doc


def check(p, manifest, page):
    """The page follows its template, its links work, and it holds the whole document in order."""
    issues = []
    with open(page, encoding="utf-8") as f:
        text = f.read()
    heads, required = info.sections(ROOT, manifest["info"]["type"])
    heads, required = ["Summary"] + heads + ["Related", "Sources"], ["Summary"] + required + ["Related", "Sources"]
    body, _ = order.strip_code(text)
    present = re.findall(r"^## (.+?)\s*$", body, re.M)
    issues += [f"missing section {h}" for h in required if h not in present]
    seen = [heads.index(h) for h in present if h in heads]
    if seen != sorted(seen):
        issues.append("sections out of template order")
    for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)\)", body):
        href = urllib.parse.unquote(m.group(1)).split("#")[0]
        if href and not re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) and not os.path.isfile(os.path.join(os.path.dirname(page), href)):
            issues.append(f"missing linked file {href}")
    issues += order.check(ROOT, manifest, {os.path.relpath(page, ROOT): (page, text)})
    for issue in issues:
        say(f"check failed: {issue}")
    return not issues


def ingest(paths, state):
    """Build a page for each document. One refusal does not stop the others."""
    ok = True
    for p in paths:
        p = p.replace(os.sep, "/")
        if not os.path.isfile(os.path.join(ROOT, p)):
            say(f"no such file: {p}")
            ok = False
            continue
        if os.path.splitext(p)[1].lower() not in rules.SUPPORTED:
            say(f"not ingested, {p}: {sources.advice(p)}")
            ok = False
            continue
        say(f"{'rebuilding' if p in state['ingested'] else 'building'} {p}")
        before = fingerprint(p)
        try:
            manifest, doc = read(p)
            page = build.build_page(manifest, ROOT)
        except sources.Gap as e:
            say(f"not ingested, {p}: {e}")
            FAILED[p] = before
            ok = False
            continue
        if not check(p, manifest, page):
            say(f"not recorded, {p}: the page did not pass its check (a bug in the engine: please report it)")
            FAILED[p] = before
            ok = False
            continue
        build.refresh(ROOT)
        build.record(ROOT, p, page, manifest["info"], doc)
        state["ingested"][p] = before  # a file edited while it was being built stays pending
        save_state(state)
        FAILED.pop(p, None)
        guessed = manifest["info"]["guessed"]
        say(f"done: {p}" + (f" (guessed: {', '.join(guessed)})" if guessed else ""))
        for n in doc["notes"]:
            say(f"check: {n}")
        if os.environ.get("WIKI_DOCX", "").strip() == "1":
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "docx_export.py")], cwd=ROOT, stdout=subprocess.DEVNULL)
    return ok


def show(p):
    """Print how the engine reads one document."""
    doc = sources.read(ROOT, p, save_assets=False, cleanup=CLEANUP)
    values = info.resolve(ROOT, p, doc, info.load_sheet(ROOT).get(p))
    print("labels: " + ", ".join(f"{k}={v}" for k, v in values.items() if k != "guessed")
          + (f"  (guessed: {', '.join(values['guessed'])})" if values["guessed"] else ""))
    for n in doc["notes"]:
        print(f"check:  {n}")
    for n, b in enumerate(doc["blocks"], 1):
        print(f"{n:>4}  {sources.describe(b)}")


def labels():
    """Write labels.csv with a row per document. Existing rows are kept as they are."""
    sheet = info.load_sheet(ROOT)
    added = 0
    for p in files()[0]:
        if p in sheet:
            continue
        try:
            values = info.resolve(ROOT, p, sources.read(ROOT, p, save_assets=False, cleanup=CLEANUP), None)
            row = {k: values.get(k, "") for k in info.FIELDS}
            row["tags"] = ", ".join(values["tags"])
        except sources.Gap as e:
            say(f"{p}: {e}")
            row = {}
        sheet[p] = row
        added += 1
    info.save_sheet(ROOT, sheet)
    say(f"labels.csv: {len(sheet)} rows, {added} new. Check titles, types and tags, then run ingest.")


def lint(state):
    today = datetime.date.today().isoformat()
    rc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "wikilint.py"), "--save", "--log"],
                        cwd=ROOT, stdout=subprocess.DEVNULL).returncode
    say(f"health check saved to outputs/{today}-lint-report.md ({'issues found' if rc else 'clean'})")
    state["last_lint"] = today
    save_state(state)


NOT_COVERED = re.compile(r"the wiki doesn['’]t cover that yet", re.I)


def asked(question, answer):
    """Log a question an agent answered, with the pages it used, in wiki/log.md. Lint lists the ones not covered."""
    question = re.sub(r"\s+", " ", question).strip()[:200]
    path = os.path.abspath(answer)
    outputs = os.path.join(ROOT, "outputs")
    if not question or not path.startswith(outputs + os.sep) or not path.endswith(".md") or not os.path.isfile(path):
        say("usage: python3 wiki.py asked \"<question>\" outputs/<saved answer>.md (the answer must be saved first)")
        return 1
    with open(path, encoding="utf-8") as f:
        text = f.read()
    used = []
    for href in re.findall(r"\]\(([^)\s]+\.md)(?:#[^)]*)?\)", text):
        target = os.path.normpath(os.path.join(os.path.dirname(path), urllib.parse.unquote(href)))
        if target.startswith(WIKI + os.sep) and os.path.basename(target) not in ("index.md", "log.md"):
            rel = os.path.relpath(target, WIKI).replace(os.sep, "/")
            if rel not in used:
                used.append(rel)
    rel_answer = os.path.relpath(path, ROOT).replace(os.sep, "/")
    lines = [f"\n## [{datetime.date.today().isoformat()}] query | {question}", f"- answer: {rel_answer}"]
    lines.append("- not covered: the wiki has no page for this yet" if NOT_COVERED.search(text)
                 else "- pages: " + (", ".join(used[:12]) or "none linked"))
    with open(os.path.join(WIKI, "log.md"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    say(f"logged: {question}" + (" (not covered)" if lines[-1].startswith("- not covered") else ""))
    return 0


def lint_due(state):
    if not state.get("last_lint"):
        return bool(state["ingested"])
    return (datetime.date.today() - datetime.date.fromisoformat(state["last_lint"])).days >= LINT_DAYS


def stable(paths, wait=3):
    """Skip files still being written or synced (OneDrive/SharePoint): their size must hold still."""
    sizes = {p: os.path.getsize(os.path.join(ROOT, p)) for p in paths}
    time.sleep(wait)
    return [p for p in paths if os.path.exists(os.path.join(ROOT, p)) and os.path.getsize(os.path.join(ROOT, p)) == sizes[p]]


def alive(pid):
    if os.name == "nt":  # os.kill(pid, 0) would end the process on Windows
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def lock():
    """One engine at a time per wiki: the watcher and a manual ingest must not write together."""
    if os.path.exists(LOCK):
        try:
            with open(LOCK) as f:
                if alive(int(f.read())):
                    return False
        except ValueError:
            pass
    with open(LOCK, "w") as f:
        f.write(str(os.getpid()))
    return True


def watch(state):
    say(f"watching raw/ every {POLL}s · health check every {LINT_DAYS} days · Ctrl+C to stop")
    try:
        while True:
            todo = pending(state)
            if todo:
                ready = stable(todo)
                if ready:
                    ingest(ready, state)
            elif lint_due(state):
                lint(state)
            time.sleep(POLL)
    except KeyboardInterrupt:
        say("stopped")


def status(state):
    ok, other = files()
    todo = pending(state)
    print(f"documents: {len(ok)} in raw/, {len(todo)} waiting")
    for p in todo:
        print(f"           - {p}")
    if other:
        print(f"skipped:   {len(other)} files the engine does not read")
        for p in other:
            print(f"           - {p}: {sources.advice(p)}")
    print(f"labels:    {str(len(info.load_sheet(ROOT))) + ' rows in labels.csv' if os.path.isfile(os.path.join(ROOT, info.SHEET)) else 'no labels.csv (python3 wiki.py labels)'}")
    print(f"wiki:      {len(build.all_pages(WIKI))} pages")
    print(f"last lint: {state.get('last_lint') or 'never'}")


def reset(confirmed):
    """Delete everything the engine built, so `ingest` can rebuild it from raw/. raw/ and labels.csv are kept."""
    built = ["wiki", "wiki-docx", "outputs", "export", ".wiki-cache", os.path.basename(STATE)]
    there = [p for p in built if os.path.exists(os.path.join(ROOT, p))]
    print("This deletes everything built from raw/:")
    for p in there:
        print(f"  {p}/" if os.path.isdir(os.path.join(ROOT, p)) else f"  {p}")
    print("Kept: raw/ (never touched), labels.csv, templates/ and the engine. Saved answers in outputs/ are deleted too.")
    if not confirmed and input("Type reset to continue: ").strip() != "reset":
        print("Nothing deleted.")
        return 1
    for p in there:
        path = os.path.join(ROOT, p)
        shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    for d in ("wiki", "outputs"):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    with open(os.path.join(WIKI, "log.md"), "w", encoding="utf-8") as f:
        f.write(f"# Wiki Log\n\n## [{datetime.date.today().isoformat()}] reset\n")
    build.refresh(ROOT)
    say("reset done. Run python3 wiki.py ingest to rebuild every page from raw/.")
    return 0


def doctor():
    ok = sys.version_info >= (3, 8)
    print(f"python     {sys.version.split()[0]} {'ok' if ok else 'needs 3.8+'}")
    for d in ("raw", "wiki", "outputs", "templates"):
        exists = os.path.isdir(os.path.join(ROOT, d))
        ok &= exists
        print(f"{d:<10} {'ok' if exists else 'missing'}")
    print(f"{'pdf':<10} {'ok (pdftohtml)' if shutil.which('pdftohtml') else 'PDFs cannot be read: install poppler-utils'}")
    return 0 if ok else 1


def main():
    args = sys.argv[1:] or ["watch"]
    cmd, state = args[0], load_state()
    if cmd in ("watch", "ingest", "labels", "reset"):
        if not lock():
            say("another wiki.py is already working on this wiki; try again when it finishes")
            sys.exit(1)
        try:
            if cmd == "watch":
                watch(state)
            elif cmd == "labels":
                labels()
            elif cmd == "reset":
                sys.exit(reset("--yes" in args))
            else:
                todo = [os.path.relpath(os.path.abspath(a), ROOT) for a in args[1:]] or pending(state)
                if not todo:
                    say("nothing waiting")
                sys.exit(0 if ingest(todo, state) else 1)
        finally:
            os.remove(LOCK)
    elif cmd == "show" and len(args) == 2:
        try:
            show(os.path.relpath(os.path.abspath(args[1]), ROOT).replace(os.sep, "/"))
        except sources.Gap as e:
            print(f"cannot be read: {e}")
            sys.exit(1)
    elif cmd == "lint":
        lint(state)
    elif cmd == "asked" and len(args) == 3:
        sys.exit(asked(args[1], args[2]))
    elif cmd == "export":
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "docx_export.py" if "--docx" in args else "export.py")], cwd=ROOT)
    elif cmd == "status":
        status(state)
    elif cmd == "doctor":
        sys.exit(doctor())
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
