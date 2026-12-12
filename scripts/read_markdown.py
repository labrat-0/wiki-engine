"""Read a Markdown (.md) file into blocks, in order.

Front matter at the top (title:, type:, summary:, department:, tags:) gives the page its labels.
Kept: headings, lists with their levels and numbers, fenced and indented code (exactly), tables,
quotes and pictures. Whole-line HTML comments and separator lines (---) are left out.
"""
import os, re, urllib.parse

from sources import Gap


FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})\s*([^`]*)$")
ATX = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$")
RULE = re.compile(r"^ {0,3}([-*_])(\s*\1){2,}\s*$")
MD_ITEM = re.compile(r"^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)|!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")


def front_matter(text):
    """Simple YAML front matter: key: value, key: [a, b], or key: followed by - items."""
    if not text.startswith("---\n"):
        return None, text
    end = re.search(r"^(---|\.\.\.)\s*$", text[4:], re.M)
    if not end:
        return None, text
    head, rest = text[4:4 + end.start()], text[4 + end.end():]
    out, key = {}, None
    for line in head.splitlines():
        m = re.match(r"^([A-Za-z_][\w -]*):\s*(.*)$", line)
        if m:
            key, value = m.group(1).strip().lower(), m.group(2).strip()
            if value.startswith("[") and value.endswith("]"):
                value = ", ".join(v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip())
            out[key] = value.strip("'\"")
        elif key and re.match(r"^\s*-\s+", line):
            item = re.sub(r"^\s*-\s+", "", line).strip().strip("'\"")
            out[key] = f"{out[key]}, {item}" if out.get(key) else item
    return out, rest


def cells(line):
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def read_markdown(path, root, rel, assets):
    """Returns (blocks, notes, front matter or None)."""
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        text = f.read().replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)
    front, text = front_matter(text)
    lines = text.split("\n")
    blocks, notes = [], []
    stack = []       # open list items: (content column, level)
    para = None      # the paragraph being collected
    here = os.path.dirname(os.path.join(root, rel))

    def image(alt, href, name):
        if href and re.match(r"^https?://", href):
            return {"kind": "image", "src": href, "alt": alt}
        if name:
            found = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(root, "raw")) for f in fs if f.lower() == name.strip().lower()]
            target = found[0] if found else ""
        else:
            target = os.path.normpath(os.path.join(here, urllib.parse.unquote(href)))
        if not os.path.isfile(target):
            raise Gap(f"picture not found: {href or name}")
        return {"kind": "image", "src": os.path.relpath(target, root).replace(os.sep, "/"), "alt": alt}

    def add_text(kind, content, **extra):
        """Text with any pictures in it split out, so each picture keeps its place."""
        parts, pos = [], 0
        for m in MD_IMAGE.finditer(content):
            parts += [content[pos:m.start()].strip(), m]
            pos = m.end()
        parts.append(content[pos:].strip())
        first = True
        for part in parts:
            if isinstance(part, str):
                if not part and not (first and kind == "item"):
                    continue
                blocks.append(dict({"kind": kind, "text": part}, **extra) if first else {"kind": "para", "text": part, "under": bool(stack)})
                first = False
            else:
                if first and kind == "item":
                    blocks.append(dict({"kind": "item", "text": ""}, **extra))
                    first = False
                blocks.append(dict(image(part.group(1) or "", part.group(2), part.group(3)), under=bool(stack)))

    def flush():
        nonlocal para
        if para:
            kind, words, extra = para
            add_text(kind, " ".join(words), **extra)
            para = None

    i = 0
    while i < len(lines):
        line = lines[i]
        indent = len(line) - len(line.lstrip())
        if not line.strip():
            flush()
            i += 1
            continue
        while stack and indent < stack[-1][0] and not MD_ITEM.match(line):
            if para and para[0] == "item":
                break
            stack.pop()
        fence = FENCE.match(line)
        if fence:
            flush()
            mark, lang, body = fence.group(2), fence.group(3).strip(), []
            i += 1
            while i < len(lines) and not re.match(r"^\s*" + re.escape(mark[0]) + "{%d,}\\s*$" % len(mark), lines[i]):
                body.append(lines[i][min(indent, len(lines[i]) - len(lines[i].lstrip())):])
                i += 1
            if i >= len(lines):
                notes.append("A code block is never closed: everything after it was read as code.")
            blocks.append({"kind": "code", "text": "\n".join(body), "lang": lang, "under": bool(stack) and indent > 0})
            i += 1
            continue
        if re.match(r"^\s*<!--.*-->\s*$", line):
            flush()
            blocks.append({"kind": "meta", "text": line.strip(), "why": "hidden comment"})
            i += 1
            continue
        heading = ATX.match(line)
        if heading and indent < 4:
            flush()
            stack.clear()
            blocks.append({"kind": "heading", "text": heading.group(2), "level": len(heading.group(1))})
            i += 1
            continue
        if i + 1 < len(lines) and "|" in line and TABLE_SEP.match(lines[i + 1]) and not para:
            rows, i = [cells(line)], i + 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(cells(lines[i]))
                i += 1
            blocks.append({"kind": "table", "rows": rows})
            continue
        if para and para[0] == "para" and len(para[1]) and re.match(r"^ {0,3}(=+|-+)\s*$", line):
            kind, words, _ = para
            para = None
            blocks.append({"kind": "heading", "text": " ".join(words), "level": 1 if "=" in line else 2})
            i += 1
            continue
        if RULE.match(line):
            flush()
            stack.clear()
            blocks.append({"kind": "meta", "text": line.strip(), "why": "separator line"})
            i += 1
            continue
        item = MD_ITEM.match(line)
        if item:
            flush()
            lead, mark, content = item.groups()
            col = len(lead) + len(mark) + 1
            while stack and len(lead) < stack[-1][0]:
                stack.pop()
            level = len(stack) + 1
            ordered = mark[0].isdigit()
            para = ("item", [content.strip()], {"level": level, "ordered": ordered, "number": int(mark[:-1]) if ordered else None})
            stack.append((col, level))
            i += 1
            continue
        quote = re.match(r"^\s*>\s?(.*)$", line)
        if quote:
            if not (para and para[2].get("quote")):
                flush()
                para = ("para", [], {"quote": True, "under": bool(stack)})
            para[1].append(quote.group(1).strip())
            i += 1
            continue
        if indent >= 4 and not stack and not para:
            body = []
            while i < len(lines) and (lines[i].startswith("    ") or not lines[i].strip()):
                body.append(lines[i][4:])
                i += 1
            blocks.append({"kind": "code", "text": "\n".join(body).rstrip("\n"), "lang": "", "under": False})
            continue
        if para:  # a wrapped line of the same paragraph or step
            para[1].append(line.strip())
        else:
            if stack and indent < stack[-1][0]:
                stack.clear()
            para = ("para", [line.strip()], {"under": bool(stack)})
        i += 1
    flush()
    return blocks, notes, front
