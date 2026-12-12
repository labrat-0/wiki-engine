"""Check that a wiki page holds its whole source, in the source's order.

Every passage taken from the source ends with <!--src:KEY:N-->, naming block N of the source
(ranges such as 3-5 are allowed). Pictures are matched by their file. KEY comes from the source's
fingerprint, so a changed source cannot pass on an old page.
"""
import os, re, urllib.parse

IMAGE = re.compile(r"!\[[^\]]*\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
MARK = re.compile(r"<!--\s*src:([0-9a-f]{8}):([\d,\s-]+?)\s*-->")
TEXT_KINDS = ("heading", "para", "item", "table")


def strip_code(text):
    """Remove fenced code. Returns (text, True if a fence is never closed)."""
    out, fence = [], None
    for line in text.split("\n"):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line.strip()[len(m.group(1)):].strip():
                fence = None
            out.append("")
        elif m:
            fence = m.group(1)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out), fence is not None


def words(text):
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return {w[:5] for w in re.findall(r"[^\W_]+", text.lower()) if len(w) > 3}


def block_text(b):
    return " ".join(" ".join(r) for r in b["rows"]) if b["kind"] == "table" else b.get("text", "")


def expand(spec):
    out = []
    for part in spec.replace(" ", "").split(","):
        a, _, b = part.partition("-")
        if a:
            out.extend(range(int(a), int(b or a) + 1))
    return out


def check(root, manifest, pages):
    """pages: {label: (path, text)} of the wiki pages that cite this source. Returns a list of problems."""
    key, blocks = manifest["key"], {b["n"]: b for b in manifest["blocks"]}
    issues, covered, used = [], set(), set()
    images = {}  # resolved picture -> block numbers, in source order
    for b in blocks.values():
        if b["kind"] == "image":
            src = b["src"] if re.match(r"^https?:", b["src"]) else os.path.normpath(os.path.join(root, b["src"]))
            images.setdefault(src, []).append(b["n"])
    for label, (path, text) in pages.items():
        body = re.sub(r"\A---\s*\n.*?\n---[^\n]*\n", "", text, flags=re.S)
        body, unclosed = strip_code(body)
        if unclosed:
            issues.append(f"{label}: a code block is never closed")
        last, since, pos = 0, [], 0
        token = re.compile(f"({MARK.pattern})|({IMAGE.pattern})")
        for m in token.finditer(body):
            since.append(body[pos:m.start()])
            pos = m.end()
            mark = MARK.fullmatch(m.group(0))
            if mark:
                found_key, spec = mark.groups()
                if found_key != key:
                    continue  # another source's marker
                numbers = expand(spec)
                unknown = [n for n in numbers if n not in blocks]
                if unknown:
                    issues.append(f"{label}: marker names blocks that do not exist: {unknown}")
                    continue
                covered.update(numbers)
                if not numbers:
                    continue
                if min(numbers) < last:
                    issues.append(f"{label}: out of order: block {min(numbers)} appears after block {last}")
                last = max(last, max(numbers))
                want = set().union(*(words(block_text(blocks[n])) for n in numbers if blocks[n]["kind"] in TEXT_KINDS))
                if want and len(want & words("".join(since))) < max(1, 0.3 * len(want)):
                    issues.append(f"{label}: text marked as block {spec.strip()} does not match the source wording")
                since = []
            else:
                href = IMAGE.fullmatch(m.group(0)).group(1)
                target = href if re.match(r"^https?:", href) else os.path.normpath(os.path.join(os.path.dirname(path), urllib.parse.unquote(href)))
                free = [n for n in images.get(target, []) if n not in used]
                if not free:
                    continue  # not a picture from this source
                n = next((n for n in free if n >= last), free[0])
                used.add(n)
                covered.add(n)
                if n < last:
                    issues.append(f"{label}: out of order: picture at block {n} appears after block {last}")
                last = max(last, n)
    lost = [n for n, b in sorted(blocks.items()) if b["kind"] != "meta" and n not in covered]
    pictures = [n for n in lost if blocks[n]["kind"] == "image"]
    if pictures:
        issues.append(f"source pictures missing from the wiki, at blocks {pictures}")
    text = [n for n in lost if blocks[n]["kind"] != "image"]
    if text:
        shown = "; ".join(f"{n} '{block_text(blocks[n])[:40]}'" for n in text[:5])
        issues.append(f"{len(text)} source blocks missing from the wiki: {shown}")
    return issues
