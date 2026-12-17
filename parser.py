"""
M3: model ke text me se tool call nikalna.

Model ko bola gaya hai ki tool chahiye to ek line likhe:
  TOOL: {"name": "read_lines", "args": {"path": "A.java", "start": 10, "end": 40}}

parse(reply) teen me se ek result deta hai:
  {"kind": "tool",  "name": ..., "args": {...}}   -> tool chalao
  {"kind": "final", "text": ...}                   -> ye final jawab hai
  {"kind": "error", "message": ...}                -> format galat, model ko batao aur retry karo

Test chalane ke liye: python parser.py
"""
import json
import re


def _extract_json_object(text, start):
    """text[start] '{' hona chahiye. Brace matching se poora object nikalta hai
    (strings ke andar ke braces ignore karta hai). Na mile to None."""
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def _load_json(raw):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # chhote models ki common galti: last item ke baad extra comma
    try:
        return json.loads(re.sub(r",\s*([}\]])", r"\1", raw))
    except json.JSONDecodeError:
        return None


def parse(reply):
    # code fence (```) hata do, kabhi kabhi model tool line fence me likh deta hai
    text = reply.replace("```json", "").replace("```", "")

    marker = re.search(r"TOOL\s*:", text)
    if not marker:
        return {"kind": "final", "text": reply.strip()}

    brace = text.find("{", marker.end())
    if brace == -1:
        return {"kind": "error", "message": "TOOL ke baad JSON object ({...}) nahi mila"}

    raw = _extract_json_object(text, brace)
    if raw is None:
        return {"kind": "error", "message": "JSON poora nahi hai (braces band nahi hue)"}

    data = _load_json(raw)
    if not isinstance(data, dict):
        return {"kind": "error", "message": "JSON valid nahi hai"}

    name = data.get("name")
    args = data.get("args", {})
    if not isinstance(name, str) or not name:
        return {"kind": "error", "message": 'JSON me "name" chahiye'}
    if not isinstance(args, dict):
        return {"kind": "error", "message": '"args" ek object hona chahiye'}
    return {"kind": "tool", "name": name, "args": args}


# ---------------- self-test ----------------
if __name__ == "__main__":
    cases = [
        # (naam, model ka nakli jawab, expected kind)
        ("sahi tool call",
         'TOOL: {"name": "search", "args": {"text": "login"}}', "tool"),
        ("tool call ke aage peeche text",
         'Pehle dekhta hoon.\nTOOL: {"name": "outline", "args": {"path": "A.java"}}\nDone.', "tool"),
        ("code fence ke andar",
         '```json\nTOOL: {"name": "list_files", "args": {"path": "."}}\n```', "tool"),
        ("args ke andar braces wali string",
         'TOOL: {"name": "search", "args": {"text": "if (x) { return }"}}', "tool"),
        ("extra comma",
         'TOOL: {"name": "read_lines", "args": {"path": "A.java", "start": 1,},}', "tool"),
        ("args missing",
         'TOOL: {"name": "list_files"}', "tool"),
        ("normal jawab, koi tool nahi",
         "Ye method user ko email se dhundhta hai.", "final"),
        ("JSON adhoora",
         'TOOL: {"name": "search", "args": {"text": "login"', "error"),
        ("TOOL ke baad JSON nahi",
         "TOOL: search login", "error"),
        ("name missing",
         'TOOL: {"args": {"path": "."}}', "error"),
        ("args object nahi hai",
         'TOOL: {"name": "search", "args": "login"}', "error"),
        ("single quotes (galat JSON)",
         "TOOL: {'name': 'search', 'args': {'text': 'login'}}", "error"),
    ]
    failed = 0
    for label, reply, expected in cases:
        got = parse(reply)
        ok = got["kind"] == expected
        failed += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {label}: {got}")
    print("\nSab pass" if not failed else f"\n{failed} fail hue")
