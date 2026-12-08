"""Shared, platform-neutral logic: settings, prompts, OCR heuristics, the AI call
(Claude Code or Codex CLI), sign-in, answer parsing, Caps Lock blink patterns and LaTeX -> Unicode / image rendering.
Nothing in here imports AppKit, Win32 or Qt."""

import base64
import functools
import shutil
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

from . import plat
from .i18n import t

# ---- static config ------------------------------------------------------------
IDLE_ICON = "TA"
CLAUDE_BIN = plat.find_claude()
CODEX_BIN = plat.find_codex()
TIMEOUT_S = 120
MAX_IMAGE_PX = 1280   # only used when the image itself has to be sent
SETTINGS_PATH = plat.SETTINGS_PATH
HISTORY_ROWS = 8

# Which CLI answers: each runs on the user's own signed-in account, no API key
PROVIDERS = {"claude": "Claude", "codex": "ChatGPT"}
# provider -> {chip label: value passed to --model}; None = the CLI's own default.
# The first label is replaced by the translated "Default".
MODELS = {
    "claude": {"Default": None, "Opus": "opus", "Sonnet": "sonnet", "Haiku": "haiku"},
    "codex": {"Default": None, "6.2 Sol": "gpt-6.2-sol", "6.1 Sol": "gpt-6.1-sol",
              "6 Luna": "gpt-6-luna"},
}
MODEL_KEYS = {"claude": "model", "codex": "gpt_model"}  # settings key per provider
INSTALL_URLS = {"claude": "https://docs.claude.com/en/docs/claude-code/setup",
                "codex": "https://developers.openai.com/codex/cli"}
EFFORTS = {"Low": "low", "Med": "medium", "High": "high", "XHigh": "xhigh", "Max": "max"}
SEND_MODES = {"Auto (text → image)": "auto", "Text only (OCR)": "text", "Image only": "image"}
CAPTURE_MODES = {"Front window": "window", "Select area each time": "select", "Saved area": "region"}
# auto = Claude decides per capture: answer a question/task, or define what it sees
QUESTION_MODES = {"Auto": "auto", "Multiple choice": "choice", "Any question": "any",
                  "Define": "define"}
QUESTION_SHORT = ["Auto", "Choice", "Any", "Define"]
QUESTION_TAGS = {"auto": "auto", "any": "any Q", "define": "define"}  # meta line / summary
MENU_BAR_MAX = 22                                # longer free-text answers get cut with …
SEND_SHORT = ["Auto", "Text", "Image"]           # chip labels, same order as SEND_MODES
CAPTURE_SHORT = ["Window", "Select", "Area"]     # chip labels, same order as CAPTURE_MODES
# what starts a capture: the hotkey, or parking the mouse in a bottom screen corner
TRIGGER_MODES = {"Hotkey": "hotkey", "↙ Corner": "left", "↘ Corner": "right", "Both ↙↘": "both"}
CORNER_EDGE = 3        # px from the corner that counts as "in" it
CORNER_DWELL = 0.15    # seconds the mouse must stay there (avoids accidental fly-bys)
CORNER_REARM = 40      # px the mouse must move away before the corner fires again
CORNER_POLL = 0.05     # seconds between mouse position checks
PANEL_W = 356
PREVIEW_W = 300   # hover preview bubble under the menu bar icon
DEFAULTS = {"provider": "claude", "model": None, "gpt_model": None, "effort": "low", "send_mode": "auto", "explain": True,
            "capture": "window", "region": None,  # region: [x, y, w, h] in screen points
            "question": "auto",  # auto | choice (A/B/C/D) | any (any task) | define (what is this)
            "caps_blink": False,  # blink the Caps Lock light: A=1, B=2, C=3...
            "settings_open": False,  # settings section of the panel expanded
            "recent_open": True,  # recent sends section of the panel expanded
            "lang": None,  # UI language: "en" / "hu"; None = the system language
            "settings_tab": 0,  # last open settings sub-tab: AI / Capture / App
            "notified_update": None,
            "tray_style": "letter",  # menu bar / tray icon: "letter", "bars" or "dots"  # newest release we already showed a notification for
            "trigger": "hotkey",  # hotkey | left | right | both (bottom screen corners)
            "hotkey": list(plat.DEFAULT_HOTKEY), "hotkey_label": plat.DEFAULT_HOTKEY_LABEL}

# System prompts. They replace the CLI's own (Claude Code's is ~18k tokens), so every word here is paid
# on every capture: keep them terse. Each ends up a few hundred tokens at most.
# Maths is written as LaTeX; the panel typesets it, the menu bar shows a Unicode version.
_MATH_RULE = "Maths as LaTeX between single $, e.g. $\\frac{3}{4}$ ($ for nothing else)."
# How short answers look (the parser and the Caps Lock blinker rely on these forms)
_ANY_RULES = (
    "Answer in the shortest correct form:\n"
    "- Multiple choice: only the letter(s) and how many options there are, e.g. B of 4 or "
    "A, C of 6 (unlettered options count as A, B, C… in order)\n"
    "- Gaps: only the missing word(s); several in order, joined by \" · \"\n"
    "- True/false: True or False for each statement, joined by \" · \"\n"
    "- Matching: 1-C · 2-A; ordering: B, D, A, C\n"
    "- Calculation: only the final result, with units\n"
    "- Translation, conversion, code output: only the result\n"
    "- Other: shortest correct answer, ≤12 words\n"
    "- Nothing to answer: ?\n" + _MATH_RULE
)
_DEFINE_RULES = (
    "Define: term → its meaning; graph or chart → its type and what it shows; formula → "
    "what it calculates; diagram, table, code, picture → what it is or does. "
    "Nothing recognisable: ?\n" + _MATH_RULE
)
SYSTEM_PROMPT_EXPLAIN = (
    "Answer the multiple-choice question from a screen capture. Reply exactly:\n"
    "ANSWER: <letter> of <number of options>, e.g. B of 4\nWHY: <one short sentence>\n"
    "Unlettered options count as A, B, C… in order. No multiple-choice question: "
    "ANSWER: ? and say why.\n" + _MATH_RULE
)
# Letter-only: shortest instructions in, a single token out
SYSTEM_PROMPT_LETTER = (
    "Answer the multiple-choice question. Reply with only the correct option's letter and "
    "how many options there are, e.g. B of 4 (unlettered options count as A, B, C… in "
    "order). If you must work it out, be brief and end with that on its own last line. "
    "No question: reply ?"
)
SYSTEM_PROMPT_ANY_EXPLAIN = (
    "Solve the question or task from a screen capture. Reply exactly:\n"
    "ANSWER: <answer>\nWHY: <one short sentence>\n" + _ANY_RULES
)
SYSTEM_PROMPT_ANY_SHORT = (
    "Solve the question or task from a screen capture. Reply with only the answer, "
    "no explanation.\n" + _ANY_RULES
)
SYSTEM_PROMPT_DEFINE_EXPLAIN = (
    "Define what a screen capture shows. Reply exactly:\n"
    "ANSWER: <what it is, ≤5 words>\nWHY: <the definition, ≤20 words>\n" + _DEFINE_RULES
)
SYSTEM_PROMPT_DEFINE_SHORT = (
    "Define what a screen capture shows. Reply with only the definition, ≤12 words.\n"
    + _DEFINE_RULES
)
# "Auto" mode: one call that decides for itself whether to answer or to define
_AUTO_ANY_RULES = _ANY_RULES.removesuffix(_MATH_RULE)  # the maths rule only once
SYSTEM_PROMPT_AUTO_EXPLAIN = (
    "If a screen capture shows a question or task, solve it (TYPE: answer); otherwise "
    "define what it shows (TYPE: define). Reply exactly:\n"
    "TYPE: answer or define\n"
    "ANSWER: <the answer, or what it is in ≤5 words>\n"
    "WHY: <one short sentence, or the definition in ≤20 words>\n"
    + _AUTO_ANY_RULES + _DEFINE_RULES
)
SYSTEM_PROMPT_AUTO_SHORT = (
    "Reply with exactly one line, no explanation:\n"
    "ANSWER: <answer> if a question or task is shown, else DEFINE: <what it is, ≤12 words>.\n"
    + _AUTO_ANY_RULES + _DEFINE_RULES
)
# Added to the system prompt for the app's language. Without one (English), definitions
# follow the language on screen. Format keywords stay English so the reply can be parsed.
LANG_RULES = {
    "hu": (
        "\nLanguage: write answers, explanations and definitions in Hungarian, even when the "
        "screen is in another language. Only a task that fixes the language (translation, "
        "foreign-language gap, grammar exercise, code) keeps it. Keep ANSWER:, WHY:, TYPE:, "
        "DEFINE:, answer/define and \"of\" (B of 4) in English."
    ),
}
_SCREEN_LANG = "\nWrite definitions in the language of the text on screen."

PROMPTS = {  # question mode -> (with explanation, answer only)
    "auto": (SYSTEM_PROMPT_AUTO_EXPLAIN, SYSTEM_PROMPT_AUTO_SHORT),
    "choice": (SYSTEM_PROMPT_EXPLAIN, SYSTEM_PROMPT_LETTER),
    "any": (SYSTEM_PROMPT_ANY_EXPLAIN, SYSTEM_PROMPT_ANY_SHORT),
    "define": (SYSTEM_PROMPT_DEFINE_EXPLAIN, SYSTEM_PROMPT_DEFINE_SHORT),
}
# Words that suggest an open question is on screen (so OCR text is enough, no image needed)
_OPEN_Q = re.compile(
    r"\?|[=+×÷^√…]|_{2,}|\.{3,}|\(\s*\)|\[\s*\]|"   # ?, maths, gaps: ___  ...  ( )  [ ]
    r"\b(solve|calculate|compute|find|what|which|who|whom|whose|when|where|how|why|name|"
    r"define|translate|convert|simplify|evaluate|explain|describe|complete|fill|match|order|"
    r"choose|select|true|false|correct|rewrite|"
    r"mi|mit|melyik|hány|hol|mikor|miért|ki|hogyan|számold|egészítsd|párosítsd|válaszd|"
    r"igaz|hamis|fordítsd|írd)\b", re.I)

# Flags that strip Claude Code down to a bare single-turn call (keeps subscription auth)
LEAN_FLAGS = [
    "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
    "--tools", "",                       # no built-in tools
    "--strict-mcp-config",               # no MCP servers
    "--setting-sources", "",             # no user/project settings, hooks
    "--disable-slash-commands",          # no skills
    "--exclude-dynamic-system-prompt-sections",
    "--no-session-persistence",
]
# The same for `codex exec`: read-only, no approvals, no user config, nothing saved.
# The system prompt replaces Codex's built-in instructions (model_instructions_file).
CODEX_FLAGS = [
    "exec", "--json", "--ephemeral", "--skip-git-repo-check", "--ignore-user-config",
    "--sandbox", "read-only", "-c", "approval_policy='never'",
    # Codex adds ~10k tokens of tools and instructions to every call. These are documented
    # switches that drop them; the app needs no tools, only the model's reply.
    "-c", "features.shell_tool=false", "-c", "features.view_image=false",
    "-c", "features.multi_agent=false", "-c", "features.apps=false",
    "-c", "web_search='disabled'", "-c", "personality='none'",
    "-c", "skills.include_instructions=false",
]
# --------------------------------------------------------------------------------

# ---- settings -------------------------------------------------------------------
def load_settings() -> dict:
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            return {**DEFAULTS, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(s: dict) -> None:
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)


class CaptureCancelled(Exception):
    pass


LAST_OCR_PATH = os.path.join(plat.LOG_DIR, "TaskbarAssistant-last-ocr.txt")

# "A) x"  "(a) x"  "A. x"  "A: x"  "[A] x"  "A) " alone  "A" alone  "A  Oxygen"
_OPT_PUNCT = re.compile(r"^\s*[\(\[]?([A-Ja-j])[\)\.\:\]](?:\s|$)")
_OPT_ALONE = re.compile(r"^\s*([A-J])\s*$")
_OPT_SPACE = re.compile(r"^\s*([A-J])\s+\S")


def _option_letters(lines: list[str]) -> list[str]:
    out = []
    for ln in lines:
        m = _OPT_PUNCT.match(ln) or _OPT_ALONE.match(ln) or _OPT_SPACE.match(ln)
        if m:
            out.append(m.group(1).upper())
    return out


def _has_letter_run(letters: list[str]) -> bool:
    """True if A, B (and maybe C, D...) appear in order - filters out 'A cat sat...' lines."""
    want = "A"
    for L in letters:
        if L == want:
            want = chr(ord(want) + 1)
        elif L == "A":
            want = "B"
    return want >= "C"  # saw at least A then B


def looks_like_mcq(text: str) -> bool:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if _has_letter_run(_option_letters(lines)):
        return True
    # unlettered options (radio buttons): a question line followed by 2+ short lines
    for i, ln in enumerate(lines):
        if ln.rstrip().endswith("?"):
            short = [x for x in lines[i + 1:i + 7] if len(x) <= 120]
            if len(short) >= 2:
                return True
    return False


def shrink_image(path: str, max_px: int) -> None:
    """Scale the PNG down so its longest side is at most max_px (never up)."""
    from PIL import Image
    with Image.open(path) as im:
        if max(im.size) <= max_px:
            return
        im.thumbnail((max_px, max_px), Image.LANCZOS)
        im.save(path, "PNG")


def build_content(image_path: str, mode: str, question: str = "choice") -> tuple[list, str]:
    """Return (message content blocks, 'text' | 'image')."""
    if mode == "text" or (mode == "auto" and question != "define"):
        text = plat.ocr(image_path)
        try:
            os.makedirs(plat.LOG_DIR, exist_ok=True)
            with open(LAST_OCR_PATH, "w", encoding="utf-8") as f:
                f.write(f"mcq detected: {looks_like_mcq(text)}\n---\n{text}")
        except OSError:
            pass
        open_q = question in ("any", "auto") and len(text.strip()) >= 12 and _OPEN_Q.search(text)
        if mode == "text" or looks_like_mcq(text) or open_q:
            return [{"type": "text", "text": text[:6000]}], "text"
    shrink_image(image_path, MAX_IMAGE_PX)
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}},
            {"type": "text", "text": "Define what is shown in this screenshot." if question == "define"
             else "Answer or define what is shown in this screenshot." if question == "auto"
             else "Answer the question in this screenshot."}], "image"


# "B of 6", "A, C of 6": option letter(s) + how many options the question has (for the icon)
_LETTERS = r"[\(\[]?[A-J][\)\]\.]?(?:\s*[,;·/&]\s*[\(\[]?[A-J][\)\]\.]?)*"
_OF_N = re.compile(rf"({_LETTERS})\s+of\s+(\d{{1,2}})\.?")


def _split_count(ans: str) -> tuple[str, int | None]:
    """'A, C of 6' -> ('A, C', 6). Anything that isn't option letters stays as it is."""
    m = _OF_N.fullmatch(ans.strip())
    if not m and len(ans) <= 40:  # decorated: "A of 2 (Yes)", "Yes (A of 2)"
        m = re.search(rf"(?<![\w(\[])({_LETTERS})\s+of\s+(\d{{1,2}})\b", ans)
    return (m.group(1).strip("([)]. "), int(m.group(2))) if m else (ans, None)


def _cli(provider: str) -> str:
    return CODEX_BIN if provider == "codex" else CLAUDE_BIN


def installed(provider: str) -> bool:
    b = _cli(provider)
    return os.path.isfile(b) or bool(shutil.which(b))


def signed_in(provider: str) -> bool | None:
    """True / False, or None if that CLI isn't installed."""
    if not installed(provider):
        return None
    cmd = ([CODEX_BIN, "login", "status"] if provider == "codex"
           else [CLAUDE_BIN, "auth", "status"])
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=20, stdin=subprocess.DEVNULL,
                             **plat.SUBPROCESS_KW)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if provider == "codex":
        return out.returncode == 0
    try:
        return bool(json.loads(out.stdout).get("loggedIn"))
    except ValueError:
        return out.returncode == 0


def sign_in(provider: str) -> None:
    """Opens a terminal running the CLI's browser sign-in, so its prompts stay visible."""
    plat.open_terminal([CODEX_BIN, "login"] if provider == "codex"
                       else [CLAUDE_BIN, "auth", "login", "--claudeai"])


def _temp_file(suffix: str, data: bytes) -> str:
    fd, path = tempfile.mkstemp(prefix="ta-", suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def _ask_claude(prompt: str, content: list, model: str | None, effort: str):
    """One lean Claude Code call -> (text, input tokens, output tokens)."""
    # The prompt goes in a file: on Windows `claude` may be a .cmd shim, and cmd.exe would
    # mangle a multi-line argument. Same behaviour on both platforms.
    prompt_file = _temp_file(".txt", prompt.encode("utf-8"))
    cmd = ([CLAUDE_BIN, *LEAN_FLAGS, "--system-prompt-file", prompt_file, "--effort", effort]
           + (["--model", model] if model else []))
    msg = {"type": "user", "message": {"role": "user", "content": content}}
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}  # force subscription
    try:
        out = subprocess.run(cmd, input=json.dumps(msg) + "\n", capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=TIMEOUT_S,
                             cwd=tempfile.gettempdir(), env=env, **plat.SUBPROCESS_KW)
    except FileNotFoundError:
        raise RuntimeError(t("cli_missing", ai="Claude")) from None
    finally:
        _remove(prompt_file)
    result = None
    for line in out.stdout.splitlines():
        if line.startswith("{"):
            ev = json.loads(line)
            if ev.get("type") == "result":
                result = ev
    if result is None:
        raise RuntimeError((out.stderr or out.stdout).strip()[-300:] or "no response from claude")
    u = result.get("usage", {})
    tok_in = sum(u.get(k, 0) for k in
                 ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return (result.get("result") or "").strip(), tok_in, u.get("output_tokens", 0)


def _ask_codex(prompt: str, content: list, model: str | None, effort: str):
    """One `codex exec` call on the signed-in ChatGPT account -> (text, in, out tokens)."""
    files = [_temp_file(".txt", prompt.encode("utf-8"))]
    # -c values are TOML: '...' is a literal string, so Windows backslashes stay as they are
    cmd = [CODEX_BIN, *CODEX_FLAGS, "-c", f"model_instructions_file='{files[0]}'",
           "-c", f"model_reasoning_effort='{effort}'"] + (["--model", model] if model else [])
    for b in content:
        if b.get("type") == "image":
            files.append(_temp_file(".png", base64.b64decode(b["source"]["data"])))
            cmd += ["--image", files[-1]]
    cmd.append("-")  # the question comes on stdin
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENAI_API_KEY", "CODEX_API_KEY")}  # force the ChatGPT sign-in
    question = "\n\n".join(b["text"] for b in content if b.get("type") == "text")
    try:
        out = subprocess.run(cmd, input=question, capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=TIMEOUT_S,
                             cwd=tempfile.gettempdir(), env=env, **plat.SUBPROCESS_KW)
    except FileNotFoundError:
        raise RuntimeError(t("cli_missing", ai="ChatGPT")) from None
    finally:
        for f in files:
            _remove(f)
    text, usage, err = None, None, None
    for line in out.stdout.splitlines():
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        kind, item = ev.get("type"), ev.get("item") or {}
        if kind == "item.completed" and item.get("type") == "agent_message":
            text = item.get("text") or ""
        elif kind == "turn.completed":
            usage = ev.get("usage") or {}
        elif kind in ("turn.failed", "error"):
            e = ev.get("error") or ev
            err = e.get("message") if isinstance(e, dict) else str(e)
    if text is None:
        raise RuntimeError(err or (out.stderr or out.stdout).strip()[-300:]
                           or "no response from codex")
    usage = usage or {}
    return text.strip(), usage.get("input_tokens", 0), usage.get("output_tokens", 0)


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def ask(provider: str, content: list, model: str | None, effort: str, explain: bool = True,
        question: str = "auto", lang: str = "en") -> tuple[str, str, int, int, str, int | None]:
    """One lean call to the chosen AI. Returns (answer, why, input tokens, output tokens,
    kind, options). The answer is one letter, '?', or a short free-text answer / definition.
    kind is what was done: "choice", "any" (answered) or "define"; in auto mode the AI picks.
    options is how many options a multiple-choice question has (None if unknown)."""
    prompt = PROMPTS.get(question, PROMPTS["choice"])[0 if explain else 1]
    if not (question == "choice" and not explain):  # a bare letter has no language
        prompt += LANG_RULES.get(lang) or (_SCREEN_LANG if question in ("define", "auto") else "")
    run = _ask_codex if provider == "codex" else _ask_claude
    text, tok_in, tok_out = run(prompt, content, model, effort)
    kind = question
    if question == "auto":
        tm = re.search(r"TYPE:\s*(\w+)", text, re.I)
        is_def = (tm.group(1).lower().startswith("def") if tm
                  else bool(re.match(r"\s*DEFINE:", text, re.I)))
        kind = "define" if is_def else "any"
    text = re.sub(r"^\s*DEFINE:", "ANSWER:", text, flags=re.I | re.M)  # answer-only format
    if kind in ("any", "define"):
        m = re.search(r"ANSWER:\s*(.+)", text)
        lines = [ln for ln in text.splitlines() if ln.strip()]
        ans = (m.group(1) if m else (lines[0] if lines else "?")).strip().strip("*`").strip()
        ans, options = _split_count(ans) if kind == "any" else (ans, None)
        lm = re.fullmatch(r"[\(\[]?([A-Ja-j])[\)\]\.:]?", ans)  # "C", "C.", "(C)" -> a letter
        letter = lm.group(1).upper() if lm and kind == "any" else (ans[:200] or "?")
    else:
        # "C of 5", "(C)", "C"; after any working, that on its own last line
        alone = re.findall(r"^\W*([A-Ja-j?])\W*(?:of\s+(\d{1,2}))?\W*$", text, re.M)
        m = re.search(r"ANSWER:\s*[(\[]?([A-Za-z?])(?![A-Za-z])(?:\W*of\s+(\d{1,2}))?", text)
        letter, n = (m.groups() if m else alone[-1] if alone else ("?", None))
        letter, options = letter.upper(), int(n) if n else None
    if not explain:
        return letter, "", tok_in, tok_out, kind, options
    why = re.search(r"WHY:\s*(.+)", text, re.S)
    return letter, (why.group(1).strip() if why else text)[:500], tok_in, tok_out, kind, options


# ---- Caps Lock light -------------------------------------------------------------
BLINK_ON_S, BLINK_OFF_S = 0.25, 0.3   # one blink
ROUND_GAP_S = 1.5                     # pause before the count repeats
BLINK_ROUNDS = 2                      # play the count twice so it's easy to catch
LETTER_GAP_S = 0.9                    # pause between letters of a multi-answer like "A, C"


def blink_groups(answer: str):
    """'C' -> [3]; 'A, C' -> [1, 3]; anything that isn't letters -> None (one long blink)."""
    a = answer.strip().upper()
    if re.fullmatch(r"[A-Z]", a):
        return [ord(a) - 64]
    if re.fullmatch(r"[A-J](\s*[,/&;·]\s*[A-J]|\s+[A-J])+", a):
        return [ord(x) - 64 for x in re.findall(r"[A-J]", a)]
    return None


class CapsBlinker:
    """Blinks the Caps Lock light through the platform's get/set. Runs in the background."""
    def __init__(self):
        self.cancel = threading.Event()
        self.lock = threading.Lock()

    def blink_letter(self, letter: str):
        """A=1 blink, B=2, ... ; '?' / '!' = one long blink."""
        self.cancel.set()  # stop a blink that's still running
        threading.Thread(target=self._run, args=(letter,), daemon=True).start()

    def _run(self, letter):
        with self.lock:
            self.cancel.clear()
            try:
                orig = plat.caps_get()
            except Exception:  # noqa: BLE001 - blinking is best effort
                return
            groups = blink_groups(letter)
            if groups:  # one burst per letter, a longer pause between letters
                pattern = []
                for g in groups:
                    pattern += [(BLINK_ON_S, BLINK_OFF_S)] * g
                    pattern[-1] = (BLINK_ON_S, LETTER_GAP_S)
                pattern[-1] = (BLINK_ON_S, BLINK_OFF_S)
            else:
                pattern = [(1.2, BLINK_OFF_S)]
            try:
                for rnd in range(BLINK_ROUNDS):
                    if rnd and self.cancel.wait(ROUND_GAP_S):
                        return
                    for on_s, off_s in pattern:
                        plat.caps_set(not orig)   # flip the light from wherever it was
                        if self.cancel.wait(on_s):
                            return
                        plat.caps_set(orig)
                        if self.cancel.wait(off_s):
                            return
            finally:
                plat.caps_set(orig)  # always leave Caps Lock as the user had it


CAPS = CapsBlinker()


# ---- maths (LaTeX) -------------------------------------------------------------------
# Claude writes maths as $...$ LaTeX. The panel and hover bubble typeset it (matplotlib
# mathtext -> inline images); the menu bar and history badges get a Unicode version.
_MATH_SPAN = re.compile(r"\$\$(.+?)\$\$|\\\((.+?)\\\)|\\\[(.+?)\\\]|\$(?!\s)([^$]+?)(?<!\s)\$", re.S)
_SUP = dict(zip("0123456789+-−=()nixyabcdefghkmoprstuvw",
                "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱˣʸᵃᵇᶜᵈᵉᶠᵍʰᵏᵐᵒᵖʳˢᵗᵘᵛʷ"))
_SUB = dict(zip("0123456789+-−=()aeoxhklmnpstij",
                "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼ"))
_TEX_SYM = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ", "iota": "ι", "kappa": "κ",
    "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ",
    "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ",
    "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "pm": "±", "mp": "∓", "times": "×", "cdot": "·", "div": "÷", "ast": "∗",
    "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "ne": "≠", "neq": "≠", "approx": "≈",
    "equiv": "≡", "sim": "∼", "propto": "∝", "ll": "≪", "gg": "≫",
    "infty": "∞", "partial": "∂", "nabla": "∇", "degree": "°", "circ": "∘", "prime": "′",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "Rightarrow": "⇒", "Leftarrow": "⇐",
    "iff": "⇔", "Leftrightarrow": "⇔", "implies": "⇒", "mapsto": "↦",
    "in": "∈", "notin": "∉", "subset": "⊂", "subseteq": "⊆", "cup": "∪", "cap": "∩",
    "emptyset": "∅", "forall": "∀", "exists": "∃", "neg": "¬", "land": "∧", "lor": "∨",
    "wedge": "∧", "vee": "∨", "oplus": "⊕",
    "sum": "∑", "prod": "∏", "int": "∫", "iint": "∬", "oint": "∮",
    "angle": "∠", "perp": "⊥", "parallel": "∥", "triangle": "△", "therefore": "∴",
    "ldots": "…", "cdots": "⋯", "dots": "…", "hbar": "ℏ", "ell": "ℓ",
    "mathbb{R}": "ℝ", "mathbb{N}": "ℕ", "mathbb{Z}": "ℤ", "mathbb{Q}": "ℚ", "mathbb{C}": "ℂ",
    "langle": "⟨", "rangle": "⟩", "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉",
    "{": "{", "}": "}", "%": "%", "$": "$", "_": "_", "&": "&", "#": "#", "|": "‖",
    ",": " ", ";": " ", ":": " ", "!": "", " ": " ", "quad": " ", "qquad": "  ",
}
_TEX_TEXT = {"text", "mathrm", "mathbf", "mathit", "mathsf", "mathtt", "textbf", "textit",
             "operatorname", "boldsymbol", "mathbb", "mathcal", "bm", "vec", "overline",
             "hat", "bar", "tilde", "dot", "underline", "displaystyle", "textstyle"}
_TEX_SKIP = {"left", "right", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr"}


def _tex_unicode(s: str) -> str:
    """Best-effort LaTeX -> one line of Unicode: \\frac{a+b}{2} -> (a+b)/2, x^2 -> x²."""
    n = len(s)

    def skip_ws(i):
        while i < n and s[i] == " ":
            i += 1
        return i

    def arg(i):  # a command argument: {...} or one atom
        i = skip_ws(i)
        if i < n and s[i] == "{":
            depth, j = 0, i
            while j < n:
                depth += {"{": 1, "}": -1}.get(s[j], 0)
                if depth == 0:
                    break
                j += 1
            return _tex_unicode(s[i + 1:j]), j + 1
        return atom(i)

    def script(text, table, mark):
        if text in ("∘", "°"):
            return "°"
        if text and all(c in table for c in text):
            return "".join(table[c] for c in text)
        return mark + (text if len(text) == 1 else "(" + text + ")")

    def atom(i):  # -> (unicode, next index)
        if i >= n:
            return "", i
        c = s[i]
        if c == "{":
            return arg(i)
        if c in "^_":
            a, j = arg(i + 1)
            return script(a, _SUP if c == "^" else _SUB, c), j
        if c in "}&":
            return "", i + 1
        if c == "~":
            return " ", i + 1
        if c == "-":
            return "−", i + 1
        if c != "\\":
            return c, i + 1
        j = i + 1
        if j < n and not s[j].isalpha():
            name, j = s[j], j + 1
        else:
            while j < n and s[j].isalpha():
                j += 1
            name = s[i + 1:j]
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            a, j = arg(j)
            b, j = arg(j)
            return f"{_wrap(a)}/{_wrap(b)}", j
        if name == "sqrt":
            root = ""
            if j < n and s[j] == "[":
                k = s.find("]", j)
                root, j = s[j + 1:k].strip(), k + 1
            a, j = arg(j)
            pre = {"": "√", "2": "√", "3": "∛", "4": "∜"}.get(root)
            return (pre or "".join(_SUP.get(ch, ch) for ch in root) + "√") + _wrap(a), j
        if name == "mathbb":
            a, j = arg(j)
            return _TEX_SYM.get(f"mathbb{{{a}}}", a), j
        if name in _TEX_TEXT:
            a, j = arg(j)
            return a + ("\u20d7" if name == "vec" else ""), j
        if name in _TEX_SKIP:  # \left( -> (   \left. -> nothing
            return ("", j + 1) if j < n and s[j] == "." else ("", j)
        if name in ("begin", "end"):
            return "", arg(j)[1]
        if name == "\\":
            return "; ", j
        return _TEX_SYM.get(name, name), j  # \sin, \log, \lim ... stay as words

    out, i = [], 0
    while i < n:
        t, i = atom(i)
        out.append(t)
    return "".join(out)


def _wrap(t: str) -> str:
    t = t.strip()
    return t if re.fullmatch(r"[\w.,′°√∛∜πθ]+", t) else f"({t})"


def _math_src(m) -> str:
    return next(g for g in m.groups() if g is not None)


def latex_to_unicode(text: str) -> str:
    """Replaces every $...$ in the text with a plain one-line Unicode version."""
    if not text or "$" not in text and "\\(" not in text and "\\[" not in text:
        return text
    return re.sub(r"[ \t]{2,}", " ",
                  _MATH_SPAN.sub(lambda m: _tex_unicode(_math_src(m).strip()).strip(), text))


_mathtext_mod = None
_math_lock = threading.Lock()


def _mathtext():
    """matplotlib's mathtext (imported once, lazily); False when it isn't installed."""
    global _mathtext_mod
    if _mathtext_mod is None:
        try:
            import matplotlib
            matplotlib.use("Agg")  # never touch a GUI backend
            from matplotlib import font_manager, rcParams
            from matplotlib.figure import Figure
            from matplotlib.mathtext import MathTextParser
            rcParams["mathtext.fontset"] = "stixsans"  # closest to the system UI font
            _mathtext_mod = (MathTextParser("path"), Figure, font_manager)
        except Exception as e:  # noqa: BLE001
            print(f"maths rendering off, falling back to Unicode: {e}", flush=True)
            _mathtext_mod = False
    return _mathtext_mod


def warm_mathtext():
    """Import matplotlib in the background at start-up so the first answer isn't slow."""
    def warm():
        with _math_lock:
            _mathtext()
    threading.Thread(target=warm, daemon=True).start()


@functools.lru_cache(maxsize=128)
def _math_png(tex: str, size: float, rgba: tuple):
    """-> (png bytes, depth below the baseline in points), or None if it can't be typeset."""
    mt = _mathtext()
    if not mt:
        return None
    parser, Figure, font_manager = mt
    src, prop, buf = f"${tex}$", font_manager.FontProperties(size=size), io.BytesIO()
    try:
        w, h, depth, _, _ = parser.parse(src, dpi=72, prop=prop)  # sizes in points
        fig = Figure(figsize=(w / 72, h / 72))
        fig.text(0, depth / h, src, fontproperties=prop, color=rgba)
        fig.savefig(buf, dpi=144, format="png", transparent=True)  # 144 dpi = sharp on Retina
    except Exception:  # noqa: BLE001  (unsupported command, bad LaTeX ...)
        return None
    return buf.getvalue(), float(depth)
