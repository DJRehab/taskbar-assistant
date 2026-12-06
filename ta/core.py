"""Shared, platform-neutral logic: settings, prompts, OCR heuristics, the Claude call,
answer parsing, Caps Lock blink patterns and LaTeX -> Unicode / image rendering.
Nothing in here imports AppKit, Win32 or Qt."""

import base64
import functools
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

# ---- static config ------------------------------------------------------------
IDLE_ICON = "TA"
CLAUDE_BIN = plat.find_claude()
TIMEOUT_S = 120
MAX_IMAGE_PX = 1280   # only used when the image itself has to be sent
SETTINGS_PATH = plat.SETTINGS_PATH
HISTORY_ROWS = 8

# label -> value passed to `claude --model` (None = Claude Code's default)
MODELS = {"Default": None, "Opus": "opus", "Sonnet": "sonnet", "Haiku": "haiku"}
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
DEFAULTS = {"model": None, "effort": "low", "send_mode": "auto", "explain": True,
            "capture": "window", "region": None,  # region: [x, y, w, h] in screen points
            "question": "auto",  # auto | choice (A/B/C/D) | any (any task) | define (what is this)
            "caps_blink": False,  # blink the Caps Lock light: A=1, B=2, C=3...
            "settings_open": False,  # settings section of the panel expanded
            "recent_open": True,  # recent sends section of the panel expanded
            "lang": None,  # UI language: "en" / "hu"; None = the system language
            "settings_tab": 0,  # last open settings sub-tab: Claude / Capture / App
            "notified_update": None,
            "tray_style": "letter",  # menu bar / tray icon: "letter", "bars" or "dots"  # newest release we already showed a notification for
            "trigger": "hotkey",  # hotkey | left | right | both (bottom screen corners)
            "hotkey": list(plat.DEFAULT_HOTKEY), "hotkey_label": plat.DEFAULT_HOTKEY_LABEL}

# Maths is written as LaTeX; the panel typesets it, the menu bar shows a Unicode version
_MATH_RULE = (
    "Write all maths (formulas, equations, expressions, powers, roots, fractions, Greek "
    "letters, units with exponents) as LaTeX between single dollar signs, e.g. "
    "$x = \\frac{-b \\pm \\sqrt{b^2-4ac}}{2a}$, $\\frac{3}{4}$, $9.81\\,\\mathrm{m/s^2}$. "
    "Plain numbers and words stay plain text. Never use $ for anything else."
)
# Replaces Claude Code's whole system prompt -> a few hundred tokens instead of ~18k
SYSTEM_PROMPT_EXPLAIN = (
    "You answer multiple-choice questions taken from a screen capture. "
    "Reply in exactly this format and nothing else:\n"
    "ANSWER: <single letter>\nWHY: <one short sentence>\n"
    "If the options have no letters (e.g. radio buttons), letter them in order A, B, C, D. "
    "If there is no multiple-choice question, reply 'ANSWER: ?' and say why.\n" + _MATH_RULE
)
# Letter-only: shorter instructions in, a single token out
SYSTEM_PROMPT_LETTER = (
    "Answer the multiple-choice question. Reply with only the correct option's letter "
    "(unlettered options count as A, B, C... in order). No question: reply ?"
)
# "Any question" mode: whatever task is on screen, answered as compactly as possible
_ANY_RULES = (
    "Rules for the answer, always as short as possible:\n"
    "- Multiple choice, one answer: only the option letter (unlettered options count as "
    "A, B, C... in order).\n"
    "- Several answers allowed (select all / checkboxes): the letters, comma separated, e.g. A, C.\n"
    "- Fill in the blank(s), gap fill, cloze, complete the sentence/table: only the missing "
    "word(s); several gaps in order, separated by ' · '.\n"
    "- True/false, yes/no: True or False (several statements: in order, separated by ' · ').\n"
    "- Matching: compact pairs, e.g. 1-C · 2-A · 3-B. Ordering: the order, e.g. B, D, A, C.\n"
    "- Calculation or equation: only the final result, with units.\n"
    "- Translation, conversion, spelling, grammar, code output: only the result.\n"
    "- Anything else (open question, explain/describe, short essay prompt): the shortest "
    "correct answer, at most 12 words.\n"
    "- Nothing to answer: ?\n" + _MATH_RULE
)
SYSTEM_PROMPT_ANY_EXPLAIN = (
    "You solve whatever question, exercise or task is shown in a screen capture. "
    "Reply in exactly this format and nothing else:\n"
    "ANSWER: <answer>\nWHY: <one short sentence>\n" + _ANY_RULES
)
SYSTEM_PROMPT_ANY_SHORT = (
    "Solve the question, exercise or task shown. Reply with only the answer, nothing else.\n"
    + _ANY_RULES
)
# "Define" mode: say what the thing on screen is, as briefly as possible
_DEFINE_RULES = (
    "Look at what is shown (it may be a graph, chart, table, diagram, formula, highlighted "
    "word or term, code, map or picture) and define it as briefly as possible:\n"
    "- Term or word: its meaning.\n"
    "- Graph or chart: the type and what it shows (the trend or key value).\n"
    "- Formula or equation: what it is and what it calculates.\n"
    "- Diagram, table, code, image: what it is / does.\n"
    "Use the language of the text on screen. Nothing recognisable: ?\n" + _MATH_RULE
)
SYSTEM_PROMPT_DEFINE_EXPLAIN = (
    "Reply in exactly this format and nothing else:\n"
    "ANSWER: <what it is, at most 5 words>\nWHY: <the definition, at most 20 words>\n"
    + _DEFINE_RULES
)
SYSTEM_PROMPT_DEFINE_SHORT = (
    "Reply with only a definition of at most 12 words, nothing else.\n" + _DEFINE_RULES
)
# "Auto" mode: one call that decides for itself whether to answer or to define
SYSTEM_PROMPT_AUTO_EXPLAIN = (
    "You look at a screen capture and do whichever fits:\n"
    "- It contains a question, exercise or task: solve it (TYPE: answer).\n"
    "- There is no question, only something to explain (a graph, chart, table, diagram, "
    "formula, term, highlighted word, code or picture): define it (TYPE: define).\n"
    "Reply in exactly this format and nothing else:\n"
    "TYPE: answer or define\n"
    "ANSWER: <the answer, or what it is in at most 5 words>\n"
    "WHY: <one short sentence, or the definition in at most 20 words>\n\n"
    + _ANY_RULES + "\n\n" + _DEFINE_RULES
)
SYSTEM_PROMPT_AUTO_SHORT = (
    "Look at the screen capture. Reply with exactly one line and nothing else:\n"
    "- 'ANSWER: <answer>' if it contains a question, exercise or task (solve it), or\n"
    "- 'DEFINE: <definition, at most 12 words>' if there is no question, only something to "
    "explain (graph, chart, table, diagram, formula, term, code, picture).\n\n"
    + _ANY_RULES + "\n\n" + _DEFINE_RULES
)
# Added to the system prompt for the app's language (English needs nothing). The format
# keywords stay English so the reply can still be parsed.
LANG_RULES = {
    "hu": (
        "\n\nLanguage: write every explanation (WHY), definition and free-text answer in "
        "Hungarian. Exceptions: answers whose language the task itself dictates (a word for a "
        "gap in a foreign-language text, a translation, a spelling or grammar exercise, code) "
        "stay in that language, and option letters stay as they are. Keep the keywords "
        "ANSWER:, WHY:, TYPE:, DEFINE: and the TYPE values answer / define exactly in English."
    ),
}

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
_OPT_PUNCT = re.compile(r"^\s*[\(\[]?([A-Ha-h])[\)\.\:\]](?:\s|$)")
_OPT_ALONE = re.compile(r"^\s*([A-H])\s*$")
_OPT_SPACE = re.compile(r"^\s*([A-H])\s+\S")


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


def ask_claude(content: list, model: str | None, effort: str, explain: bool = True,
               question: str = "auto", lang: str = "en") -> tuple[str, str, int, int, str]:
    """One lean Claude Code call. Returns (answer, why, input tokens, output tokens, kind).
    The answer is one letter, '?', or a short free-text answer / definition.
    kind is what was done: "choice", "any" (answered) or "define"; in auto mode Claude picks."""
    prompt = PROMPTS.get(question, PROMPTS["choice"])[0 if explain else 1]
    if not (question == "choice" and not explain):  # a bare letter has no language
        prompt += LANG_RULES.get(lang, "")
    # The prompt goes in a file: on Windows `claude` may be a .cmd shim, and cmd.exe would
    # mangle a multi-line argument. Same behaviour on both platforms.
    fd, prompt_file = tempfile.mkstemp(prefix="ta-prompt-", suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(prompt)
    cmd = ([CLAUDE_BIN, *LEAN_FLAGS, "--system-prompt-file", prompt_file, "--effort", effort]
           + (["--model", model] if model else []))
    msg = {"type": "user", "message": {"role": "user", "content": content}}
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}  # force subscription
    try:
        out = subprocess.run(cmd, input=json.dumps(msg) + "\n", capture_output=True, text=True,
                             encoding="utf-8", errors="replace", timeout=TIMEOUT_S,
                             cwd=tempfile.gettempdir(), env=env, **plat.SUBPROCESS_KW)
    finally:
        try:
            os.remove(prompt_file)
        except OSError:
            pass
    result = None
    for line in out.stdout.splitlines():
        if line.startswith("{"):
            ev = json.loads(line)
            if ev.get("type") == "result":
                result = ev
    if result is None:
        raise RuntimeError((out.stderr or out.stdout).strip()[-300:] or "no response from claude")
    text = (result.get("result") or "").strip()
    u = result.get("usage", {})
    tok_in = sum(u.get(k, 0) for k in
                 ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    tok_out = u.get("output_tokens", 0)
    kind = question
    if question == "auto":
        t = re.search(r"TYPE:\s*(\w+)", text, re.I)
        is_def = (t.group(1).lower().startswith("def") if t
                  else bool(re.match(r"\s*DEFINE:", text, re.I)))
        kind = "define" if is_def else "any"
        text = re.sub(r"^\s*DEFINE:", "ANSWER:", text, flags=re.I | re.M)  # answer-only format
    if kind in ("any", "define"):
        m = re.search(r"ANSWER:\s*(.+)", text)
        lines = [ln for ln in text.splitlines() if ln.strip()]
        ans = (m.group(1) if m else (lines[0] if lines else "?")).strip().strip("*`").strip()
        lm = re.fullmatch(r"[\(\[]?([A-Ha-h])[\)\]\.:]?", ans)  # "C", "C.", "(C)" -> a letter
        letter = lm.group(1).upper() if lm and kind == "any" else (ans[:200] or "?")
    else:
        m = (re.search(r"ANSWER:\s*([A-Za-z?])", text)
             or re.match(r"^\W*([A-Ha-h?])\b", text))  # letter-only replies: "C", "C.", "(C)"
        letter = m.group(1).upper() if m else "?"
    if not explain:
        return letter, "", tok_in, tok_out, kind
    why = re.search(r"WHY:\s*(.+)", text, re.S)
    return letter, (why.group(1).strip() if why else text)[:500], tok_in, tok_out, kind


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
    if re.fullmatch(r"[A-H](\s*[,/&;]\s*[A-H]|\s+[A-H])+", a):
        return [ord(x) - 64 for x in re.findall(r"[A-H]", a)]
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
