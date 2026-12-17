"""
M4: agent ka basic loop. llm.py + parser.py + tools.py ko jodta hai.
(Plan aur checkpoint M5 me aayenge.)

Ek sawal ka flow:
  model ko history bhejo -> jawab parse karo ->
    tool call?  -> tool chalao, result history me append, dobara model ko bhejo
    final text? -> wahi jawab hai, ruk jao
    error?      -> ek baar retry, phir ruk jao
"""
import json

import llm
from parser import parse
from tools import run_tool

MAX_TOOL_CALLS = 5       # ek sawal ke liye max tool calls
MAX_RETRIES = 1          # galat format par sirf ek baar dobara poochna
MAX_HISTORY_CHARS = 9000 # -c 4096 context ke liye mota andaza (v2 me behtar karenge)

SYSTEM_PROMPT = """You are a code assistant working inside the user's project folder.
You can look at the project with these tools:

list_files   args: {"path": "."}
outline      args: {"path": "src/Main.java"}            (classes and methods with line numbers)
search       args: {"text": "login"}                    (matching lines with file and line number)
read_lines   args: {"path": "src/Main.java", "start": 10, "end": 40}

To use a tool, reply with ONLY one line in exactly this format:
TOOL: {"name": "outline", "args": {"path": "src/Main.java"}}

Rules:
- Use at most one tool per reply.
- Do not guess code. If you need to see code, use a tool first.
- Prefer outline or search first, then read_lines for just the part you need.
- When you have enough information, answer in plain text with no TOOL line."""


class Agent:
    def __init__(self, chat=llm.chat, verbose=True):
        self.chat = chat
        self.verbose = verbose
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _log(self, text):
        if self.verbose:
            print(text)

    def _history_chars(self):
        return sum(len(m["content"]) for m in self.messages)

    def ask(self, question):
        # History sirf end me badhti hai (prefix cache ke liye). Bahut bhar jaye to reset.
        if self._history_chars() > MAX_HISTORY_CHARS:
            self._log("  [history bhar gayi, naye sire se shuru]")
            self.messages = self.messages[:1]

        self.messages.append({"role": "user", "content": question})
        tool_calls = 0
        retries = 0

        while True:
            reply = self.chat(self.messages)
            result = parse(reply)

            if result["kind"] == "final":
                self.messages.append({"role": "assistant", "content": reply})
                return result["text"]

            if result["kind"] == "error":
                if retries >= MAX_RETRIES:
                    self.messages.append({"role": "assistant", "content": reply})
                    return f"(Model ka tool call samajh nahi aaya: {result['message']})"
                retries += 1
                self._log(f"  [format galat: {result['message']}, retry]")
                self.messages.append({"role": "assistant", "content": reply})
                self.messages.append({"role": "user", "content": (
                    f"Format galat tha: {result['message']}. "
                    'Ya to ek line likho: TOOL: {"name": "...", "args": {...}} '
                    "ya seedha plain text me jawab do.")})
                continue

            # result["kind"] == "tool"
            if tool_calls >= MAX_TOOL_CALLS:
                return self._force_final(reply)

            tool_calls += 1
            name, args = result["name"], result["args"]
            self._log(f"  [tool {tool_calls}/{MAX_TOOL_CALLS}] {name} {json.dumps(args)}")
            output = run_tool(name, args)
            self.messages.append({"role": "assistant", "content": reply})
            self.messages.append({"role": "user", "content": f"TOOL RESULT ({name}):\n{output}"})

    def _force_final(self, last_reply):
        """Tool limit khatam. Model se bolo ki ab jo mila usi se jawab de."""
        self._log("  [tool limit poori, final jawab maang raha hoon]")
        self.messages.append({"role": "assistant", "content": last_reply})
        self.messages.append({"role": "user", "content": (
            "Tool limit khatam. Ab koi tool mat use karo. "
            "Jo information mili hai usi se plain text me jawab do.")})
        reply = self.chat(self.messages)
        self.messages.append({"role": "assistant", "content": reply})
        result = parse(reply)
        if result["kind"] == "final":
            return result["text"]
        return "(Limit tak koi final jawab nahi bana. Sawal ko aur specific karke pucho.)"
