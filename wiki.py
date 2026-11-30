#!/usr/bin/env python3
"""Wiki Engine: drop files into raw/ and the wiki builds itself.

  python3 wiki.py              # same as `watch`
  python3 wiki.py watch        # watch raw/, ingest new or changed files, lint weekly
  python3 wiki.py ingest       # ingest everything pending once, then exit
  python3 wiki.py ingest raw/notes.md
  python3 wiki.py lint         # mechanical lint (no model) + agent audit
  python3 wiki.py export       # plain Markdown + images for Notion and other readers
  python3 wiki.py export --docx  # Word copies in wiki-docx/ for Copilot Studio and Microsoft 365 Copilot
  python3 wiki.py status       # which agent, what is pending, last lint
  python3 wiki.py doctor       # check the setup

The agent is detected automatically (claude, codex, opencode, copilot, grok), or set it with
WIKI_AGENT=<name>, or use any CLI with WIKI_AGENT_CMD="my-agent --prompt" (the prompt is appended).
No dependencies beyond Python 3.8+.
"""
import datetime, hashlib, json, os, shlex, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW, WIKI, OUT = (os.path.join(ROOT, d) for d in ("raw", "wiki", "outputs"))
STATE = os.path.join(ROOT, ".wiki-state.json")
LOCK = os.path.join(ROOT, ".wiki.lock")
POLL = int(os.environ.get("WIKI_POLL_SECONDS", "10"))
LINT_DAYS = int(os.environ.get("WIKI_LINT_DAYS", "7"))
# WIKI_DOCX=1 refreshes wiki-docx/ (Word copies) after every ingest, for Copilot Studio over SharePoint.
# Files that are sources to ingest. Everything else in raw/ (images, video, scripts) is an asset
# that sources link to; assets are kept, never ingested on their own.
SOURCE_EXT = {".md", ".markdown", ".txt", ".pdf", ".docx", ".html", ".htm", ".csv", ".json", ".rtf", ".pptx", ".xlsx"}
SKIP_DIRS = {"assets"}

AGENTS = {  # name -> headless command; {prompt} is replaced by the task (appended if absent)
    "claude": ["claude", "-p", "{prompt}", "--allowedTools", "Read,Glob,Grep,Write,Edit"],
    "codex": ["codex", "exec", "--full-auto", "{prompt}"],
    "opencode": ["opencode", "run", "{prompt}"],
    "copilot": ["copilot", "--allow-all-tools", "-p", "{prompt}"],
    "grok": ["grok", "-p", "{prompt}"],
}
RETRY_SECONDS = int(os.environ.get("WIKI_RETRY_SECONDS", "300"))


def now():
    return datetime.datetime.now().strftime("%H:%M:%S")


def say(msg):
    print(f"[{now()}] {msg}", flush=True)


def load_state():
    try:
        return json.load(open(STATE))
    except Exception:
        return {"ingested": {}, "last_lint": ""}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1)


def agent_cmd():
    custom = os.environ.get("WIKI_AGENT_CMD")
    if custom:
        return "custom", shlex.split(custom)
    want = os.environ.get("WIKI_AGENT", "").lower()
    order = [want] if want else list(AGENTS)
    for name in order:
        if name in AGENTS and shutil.which(AGENTS[name][0]):
            return name, list(AGENTS[name])
    return None, None


def sources():
    out = []
    for dp, dirs, fs in os.walk(RAW):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in fs:
            if not f.startswith(".") and os.path.splitext(f)[1].lower() in SOURCE_EXT:
                out.append(os.path.relpath(os.path.join(dp, f), ROOT))
    return sorted(out)


def digest(path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


FAILED = {}  # path -> time of last failed ingest (watch mode backs off before retrying)


def pending(state, backoff=False):
    out = [p for p in sources() if state["ingested"].get(p) != digest(p)]
    if backoff:
        out = [p for p in out if time.time() - FAILED.get(p, 0) >= RETRY_SECONDS]
    return out


CACHE = os.path.join(ROOT, ".wiki-cache", "extracted")


def _xml_text(data, para_tags):
    import re as _re
    text = data.decode("utf-8", "ignore")
    for tag in para_tags:
        text = text.replace(f"</{tag}>", "\n")
    text = _re.sub(r"<[^>]+>", "", text)
    import html as _html
    return _re.sub(r"\n{3,}", "\n\n", _html.unescape(text)).strip()


def extract(p):
    """Turn Word, PowerPoint, Excel and PDF files into plain text the agent can read.
    Returns the path of the extracted .md (in .wiki-cache/, never in raw/), or None if not needed."""
    import re as _re, zipfile
    ext = os.path.splitext(p)[1].lower()
    src = os.path.join(ROOT, p)
    out = os.path.join(CACHE, p + ".md")
    parts = []
    try:
        if ext == ".docx":
            with zipfile.ZipFile(src) as z:
                parts.append(_xml_text(z.read("word/document.xml"), ["w:p"]))
        elif ext == ".pptx":
            with zipfile.ZipFile(src) as z:
                slides = sorted((n for n in z.namelist() if _re.match(r"ppt/slides/slide\d+\.xml$", n)),
                                key=lambda n: int(_re.findall(r"\d+", n)[-1]))
                for i, n in enumerate(slides, 1):
                    parts.append(f"## Slide {i}\n\n" + _xml_text(z.read(n), ["a:p"]))
        elif ext == ".xlsx":
            with zipfile.ZipFile(src) as z:
                names = z.namelist()
                shared = []
                if "xl/sharedStrings.xml" in names:
                    shared = [_xml_text(si, []) for si in _re.findall(rb"<si>.*?</si>", z.read("xl/sharedStrings.xml"), _re.S)]
                for n in sorted(x for x in names if _re.match(r"xl/worksheets/sheet\d+\.xml$", x)):
                    rows = []
                    for row in _re.findall(rb"<row[^>]*>(.*?)</row>", z.read(n), _re.S):
                        cells = []
                        for attrs, body in _re.findall(rb"<c([^>]*)>(.*?)</c>", row, _re.S):
                            v = _re.search(rb"<v>(.*?)</v>", body) or _re.search(rb"<t[^>]*>(.*?)</t>", body)
                            val = v.group(1).decode("utf-8", "ignore") if v else ""
                            if b't="s"' in attrs and val.isdigit() and int(val) < len(shared):
                                val = shared[int(val)]
                            cells.append(val.replace("|", "/"))
                        rows.append("| " + " | ".join(cells) + " |")
                    parts.append(f"## {os.path.basename(n)[:-4]}\n\n" + "\n".join(rows))
        elif ext == ".pdf" and shutil.which("pdftotext"):
            r = subprocess.run(["pdftotext", "-layout", src, "-"], capture_output=True, text=True)
            parts.append(r.stdout)
        else:
            return None
    except Exception as e:
        say(f"could not extract text from {p} ({e}); the agent will try the original")
        return None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(f"<!-- text extracted from {p} by wiki.py; cite the original -->\n\n" + "\n\n".join(parts))
    return os.path.relpath(out, ROOT)


def run_agent(prompt):
    name, cmd = agent_cmd()
    if not cmd:
        say("no agent found. Install one (claude, codex, opencode, copilot, grok) or set WIKI_AGENT_CMD.")
        return False
    say(f"agent: {name}")
    try:
        full = [prompt if a == "{prompt}" else a for a in cmd]
        full[0] = shutil.which(full[0]) or full[0]  # Windows: claude.cmd, codex.cmd ...
        if "{prompt}" not in cmd:
            full.append(prompt)
        return subprocess.run(full, cwd=ROOT).returncode == 0
    except FileNotFoundError:
        say(f"could not start {cmd[0]}")
        return False


def ingest(paths, state):
    for p in paths:
        changed = p in state["ingested"]
        say(f"{'re-ingesting changed' if changed else 'ingesting'} {p}")
        x = extract(p)
        helper = (f"Its text has been extracted for you to {x}: read that file, and treat {p} as the source you cite. "
                  if x else "")
        prompt = (f"Follow the Ingest (Compilation) Workflow in AGENTS.md for the source file {p}. {helper}"
                  f"{'This source changed since it was last ingested: update the existing pages, do not duplicate them. ' if changed else ''}"
                  "Write every page on its template from templates/ (pick the right type; keep the headings and required sections). Never modify anything in raw/. Preserve every asset link with standard Markdown image links and alt text, "
                  "update wiki/index.md and append the ingest to wiki/log.md. Work without asking questions.")
        if run_agent(prompt):
            state["ingested"][p] = digest(p)
            save_state(state)
            say(f"done: {p}")
            if os.environ.get("WIKI_DOCX", "").strip() == "1":  # keep Word copies fresh for Copilot Studio / M365 Copilot
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "docx_export.py")], cwd=ROOT, stdout=subprocess.DEVNULL)
                say("refreshed wiki-docx/")
        else:
            FAILED[p] = time.time()
            say(f"ingest failed for {p}; retrying in {RETRY_SECONDS // 60} min")
            return False
    return True


def lint(state, with_agent=True):
    today = datetime.date.today().isoformat()
    rc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "wikilint.py"), "--save", "--log"],
                        cwd=ROOT, stdout=subprocess.DEVNULL).returncode
    say(f"mechanical lint saved to outputs/{today}-lint-report.md ({'issues found' if rc else 'clean'})")
    if with_agent and agent_cmd()[1]:
        run_agent(f"Run the Lint Workflow in AGENTS.md (section 'Scheduled Lint'). Start from outputs/{today}-lint-report.md. "
                  "Report and recommend only: do not delete pages or rewrite content. Append findings to wiki/log.md under "
                  f"'## [{today}] lint | scheduled' and save the full audit to outputs/{today}-agent-lint.md. Work without asking questions.")
    state["last_lint"] = today
    save_state(state)


def lint_due(state):
    if not state.get("last_lint"):
        return bool(state["ingested"])  # first lint once there is something to lint
    last = datetime.date.fromisoformat(state["last_lint"])
    return (datetime.date.today() - last).days >= LINT_DAYS


def stable(paths, wait=3):
    """Skip files still being written or synced (OneDrive/SharePoint): size must hold still."""
    sizes = {p: os.path.getsize(os.path.join(ROOT, p)) for p in paths}
    time.sleep(wait)
    return [p for p in paths if os.path.exists(os.path.join(ROOT, p)) and os.path.getsize(os.path.join(ROOT, p)) == sizes[p]]


def alive(pid):
    if os.name == "nt":  # os.kill(pid, 0) would terminate the process on Windows
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def locked():
    if os.path.exists(LOCK):
        try:
            if alive(int(open(LOCK).read())):
                return True
        except ValueError:
            pass
    open(LOCK, "w").write(str(os.getpid()))
    return False


def watch():
    if locked():
        say("another watcher is already running for this wiki")
        return
    state = load_state()
    name, _ = agent_cmd()
    say(f"watching raw/ every {POLL}s · agent: {name or 'none found'} · lint every {LINT_DAYS} days · Ctrl+C to stop")
    try:
        while True:
            todo = pending(state, backoff=True)
            if todo:
                ready = stable(todo)
                if ready:
                    ingest(ready, state)
            elif not pending(state) and lint_due(state):
                lint(state)
            time.sleep(POLL)
    except KeyboardInterrupt:
        say("stopped")
    finally:
        if os.path.exists(LOCK):
            os.remove(LOCK)


def status():
    state = load_state()
    name, cmd = agent_cmd()
    todo = pending(state)
    pages = [f for f in os.listdir(WIKI) if f.endswith(".md") and f not in ("index.md", "log.md")]
    print(f"agent:     {name or 'none found'}{'  (' + ' '.join(cmd) + ')' if cmd else ''}")
    print(f"sources:   {len(sources())} in raw/, {len(todo)} pending")
    for p in todo:
        print(f"           - {p}")
    print(f"wiki:      {len(pages)} pages")
    print(f"last lint: {state.get('last_lint') or 'never'}")


def doctor():
    ok = True
    print(f"python     {sys.version.split()[0]} {'ok' if sys.version_info >= (3, 8) else 'needs 3.8+'}")
    for d in ("raw", "raw/assets", "wiki", "outputs"):
        exists = os.path.isdir(os.path.join(ROOT, d)); ok &= exists
        print(f"{d:<10} {'ok' if exists else 'missing'}")
    for f in ("AGENTS.md", "wiki/index.md", "wiki/log.md"):
        exists = os.path.isfile(os.path.join(ROOT, f)); ok &= exists
        print(f"{f:<10} {'ok' if exists else 'missing'}")
    found = [n for n, c in AGENTS.items() if shutil.which(c[0])]
    print(f"agents     {', '.join(found) if found else 'none found: install Claude Code, Codex, OpenCode, Copilot CLI or Grok CLI, or set WIKI_AGENT_CMD'}")
    name, _ = agent_cmd()
    print(f"using      {name or '-'}")
    return 0 if ok and name else 1


def main():
    args = sys.argv[1:] or ["watch"]
    cmd = args[0]
    state = load_state()
    if cmd == "watch":
        watch()
    elif cmd == "ingest":
        todo = [os.path.relpath(os.path.abspath(a), ROOT) for a in args[1:]] or pending(state)
        if not todo:
            say("nothing pending")
        sys.exit(0 if ingest(todo, state) else 1)
    elif cmd == "lint":
        lint(state, with_agent="--no-agent" not in args)
    elif cmd == "export":
        script = "docx_export.py" if "--docx" in args else "export.py"
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script)], cwd=ROOT)
    elif cmd == "status":
        status()
    elif cmd == "doctor":
        sys.exit(doctor())
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
