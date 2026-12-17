"""
M2: agent ke 4 read-only tools. Model ke bina bhi chala sakte ho:
  python tools.py list_files .
  python tools.py outline src/main/java/AuthService.java
  python tools.py search login
  python tools.py read_lines AuthService.java 40 70
"""
import os
import re
import sys

ROOT = os.path.abspath(".")          # sirf is folder ke andar ki files allowed
SKIP_DIRS = {".git", "node_modules", "target", "build", "__pycache__", ".idea", ".venv"}
TEXT_EXT = {".java", ".py", ".js", ".ts", ".jsx", ".tsx", ".xml", ".json", ".md",
            ".txt", ".properties", ".yml", ".yaml", ".sql", ".html", ".css", ".gradle"}
MAX_RESULT_CHARS = 3000              # har tool result ki limit
MAX_LINES = 150                      # read_lines ek baar me itni lines tak


def _safe_path(path):
    full = os.path.abspath(path)
    if full != ROOT and not full.startswith(ROOT + os.sep):
        raise ValueError("path project folder ke bahar hai")
    return full


def _cut(text):
    if len(text) > MAX_RESULT_CHARS:
        return text[:MAX_RESULT_CHARS] + "\n...(result kaat diya gaya, query chhoti karo)"
    return text


def _walk(base):
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for f in sorted(files):
            yield os.path.join(root, f)


def _rel(p):
    return os.path.relpath(p, ROOT)


# ---------- Tool 1: list_files ----------
def list_files(path="."):
    base = _safe_path(path)
    if not os.path.isdir(base):
        return f"Error: folder nahi mila: {path}"
    files = [_rel(p) for p in _walk(base)]
    shown = files[:100]
    out = "\n".join(shown) or "(khaali)"
    if len(files) > 100:
        out += f"\n...aur {len(files) - 100} files (path chhota karke dekho)"
    return _cut(out)


# ---------- Tool 2: outline ----------
CLASS_RE = re.compile(
    r"^\s*(?:(?:public|protected|private|static|final|abstract|sealed)\s+)*"
    r"(class|interface|enum|record)\s+(\w+)")
METHOD_RE = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*"
    r"(?:(?:public|protected|private|static|final|abstract|synchronized|default)\s+)*"
    r"(?:<[^>]+>\s+)?([\w.?]+(?:<[^()]*>)?(?:\[\])*)\s+(\w+)\s*\([^;]*$")
NOT_METHOD = {"if", "for", "while", "switch", "catch", "return", "new", "else",
              "throw", "synchronized", "try"}
PY_RE = re.compile(r"^\s*(class|def)\s+(\w+)")


def outline(path):
    full = _safe_path(path)
    if not os.path.isfile(full):
        return f"Error: file nahi mili: {path}"
    ext = os.path.splitext(full)[1]
    lines = []
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        for no, line in enumerate(f, 1):
            if ext == ".py":
                m = PY_RE.match(line)
                if m:
                    lines.append(f"{no}: {m.group(1)} {m.group(2)}")
                continue
            m = CLASS_RE.match(line)
            if m:
                lines.append(f"{no}: {m.group(1)} {m.group(2)}")
                continue
            m = METHOD_RE.match(line)
            if m and m.group(2) not in NOT_METHOD and m.group(1) not in NOT_METHOD:
                lines.append(f"{no}: {line.strip()[:100]}")
    return _cut("\n".join(lines) or "(koi class/method nahi mila)")


# ---------- Tool 3: search ----------
def search(text, path="."):
    base = _safe_path(path)
    needle = text.lower()
    hits = []
    targets = [base] if os.path.isfile(base) else _walk(base)
    for p in targets:
        if os.path.splitext(p)[1] not in TEXT_EXT:
            continue
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                for no, line in enumerate(f, 1):
                    if needle in line.lower():
                        hits.append(f"{_rel(p)}:{no}: {line.strip()[:120]}")
        except OSError:
            continue
        if len(hits) >= 30:
            break
    return _cut("\n".join(hits) or f"'{text}' kahin nahi mila")


# ---------- Tool 4: read_lines ----------
def read_lines(path, start=1, end=None):
    full = _safe_path(path)
    if not os.path.isfile(full):
        return f"Error: file nahi mili: {path}"
    start = max(1, int(start))
    end = int(end) if end is not None else start + MAX_LINES - 1
    end = min(end, start + MAX_LINES - 1)
    out = []
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        for no, line in enumerate(f, 1):
            if no > end:
                break
            if no >= start:
                out.append(f"{no}: {line.rstrip()}")
    return _cut("\n".join(out) or "(is range me kuch nahi)")


TOOLS = {
    "list_files": list_files,
    "outline": outline,
    "search": search,
    "read_lines": read_lines,
}


def run_tool(name, args):
    """Agent isi ko call karega. Kabhi crash nahi karta, error text wapas deta hai."""
    if name not in TOOLS:
        return f"Error: '{name}' naam ka tool nahi hai. Available: {', '.join(TOOLS)}"
    try:
        return TOOLS[name](**args)
    except TypeError:
        return f"Error: '{name}' ke arguments galat hain"
    except Exception as e:
        return f"Error: {e}"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    print(run_tool(sys.argv[1], dict(zip(
        {"list_files": ["path"], "outline": ["path"], "search": ["text", "path"],
         "read_lines": ["path", "start", "end"]}.get(sys.argv[1], []),
        sys.argv[2:]))))
