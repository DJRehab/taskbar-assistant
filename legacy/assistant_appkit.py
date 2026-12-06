#!/usr/bin/env python3
"""Taskbar Assistant - menu bar demo app for macOS.

Hold the hotkey (default: Control + Option), or park the mouse in a bottom
screen corner (hot corner, optional) -> captures the front window ->
reads it on-device (Vision OCR) -> one lean call to Claude through your
logged-in Claude Code CLI (your subscription, no API key) -> the menu bar
icon turns into the answer letter. Click the icon for the mini panel:
answer + explanation, model / effort / send mode / hotkey settings.
Settings are saved to ~/.config/taskbar-assistant/settings.json.
"""

import base64
import functools
import io
import ctypes
import ctypes.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import math
import time

import objc
from AppKit import (
    NSAnimationContext, NSAppearance, NSApplication, NSApplicationActivationPolicyAccessory,
    NSAttributedString, NSBezierPath, NSColor, NSCompositingOperationClear, NSCursor, NSEvent,
    NSFont, NSFontAttributeName, NSFontDescriptorSystemDesignRounded, NSFontWeightBold,
    NSFontWeightSemibold, NSForegroundColorAttributeName, NSGradient, NSGraphicsContext, NSShadow, NSImage, NSKernAttributeName,
    NSLayoutAttributeCenterY, NSLayoutAttributeLeading, NSLayoutAttributeTop, NSMakeRect,
    NSPanel, NSPointInRect, NSRectFill, NSRectFillUsingOperation, NSScreen, NSStackView,
    NSStatusBar, NSString, NSTextField, NSTrackingArea, NSURL, NSView, NSVisualEffectView,
    NSWindow, NSWorkspace, NSColorSpace, NSTextAttachment, NSMutableAttributedString,
)
from Foundation import NSData, NSObject, NSRunLoop, NSRunLoopCommonModes, NSTimer
from PyObjCTools import AppHelper
from pynput import keyboard

# ---- static config ------------------------------------------------------------
IDLE_ICON = "TA"
CLAUDE_BIN = shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")
TIMEOUT_S = 120
MAX_IMAGE_PX = 1280   # only used when the image itself has to be sent
SETTINGS_PATH = os.path.expanduser("~/.config/taskbar-assistant/settings.json")
HISTORY_ROWS = 5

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
            "trigger": "hotkey",  # hotkey | left | right | both (bottom screen corners)
            "hotkey": ["ctrl", "alt"], "hotkey_label": "⌃ Control + ⌥ Option"}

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

MOD_NAMES = {
    keyboard.Key.ctrl: "ctrl", keyboard.Key.ctrl_l: "ctrl", keyboard.Key.ctrl_r: "ctrl",
    keyboard.Key.alt: "alt", keyboard.Key.alt_l: "alt", keyboard.Key.alt_r: "alt",
    keyboard.Key.cmd: "cmd", keyboard.Key.cmd_l: "cmd", keyboard.Key.cmd_r: "cmd",
    keyboard.Key.shift: "shift", keyboard.Key.shift_l: "shift", keyboard.Key.shift_r: "shift",
}
MOD_SYMBOLS = {"ctrl": "⌃ Control", "alt": "⌥ Option", "cmd": "⌘ Command", "shift": "⇧ Shift"}
MOD_ORDER = ["ctrl", "alt", "shift", "cmd"]


# ---- settings -------------------------------------------------------------------
def load_settings() -> dict:
    try:
        with open(SETTINGS_PATH) as f:
            return {**DEFAULTS, **json.load(f)}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(s: dict) -> None:
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    with open(SETTINGS_PATH, "w") as f:
        json.dump(s, f, indent=2)


def key_id(key) -> str:
    if key in MOD_NAMES:
        return MOD_NAMES[key]
    if isinstance(key, keyboard.Key):
        return key.name
    if getattr(key, "vk", None) is not None:
        return f"vk:{key.vk}"
    return f"char:{key.char}"


def key_label(key) -> str:
    kid = key_id(key)
    if kid in MOD_SYMBOLS:
        return MOD_SYMBOLS[kid]
    if isinstance(key, keyboard.Key):
        return key.name.upper()
    return (key.char or kid).upper()


# ---- capture / OCR / Claude -----------------------------------------------------
def front_window_id() -> int | None:
    """Id of the frontmost other app's main window (skips menu bar, Dock, our panel)."""
    import Quartz
    me = os.getpid()
    front = NSWorkspace.sharedWorkspace().frontmostApplication()
    front_pid = front.processIdentifier() if front else None
    wins = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID) or []
    candidates = []
    for w in wins:  # ordered front to back
        b = w.get("kCGWindowBounds", {})
        if (w.get("kCGWindowLayer") == 0 and w.get("kCGWindowOwnerPID") != me
                and b.get("Width", 0) > 200 and b.get("Height", 0) > 150):
            candidates.append(w)
    for w in candidates:
        if w.get("kCGWindowOwnerPID") == front_pid:
            return int(w["kCGWindowNumber"])
    return int(candidates[0]["kCGWindowNumber"]) if candidates else None


class CaptureCancelled(Exception):
    pass


def capture_screen(workdir: str, mode: str = "window", region=None) -> str:
    path = os.path.join(workdir, f"shot_{int(time.time() * 1000)}.png")
    if mode == "select":  # native crosshair selection, Esc cancels
        subprocess.run(["screencapture", "-i", "-s", "-x", "-t", "png", path],
                       check=False, capture_output=True)
        if not os.path.exists(path):
            raise CaptureCancelled()
        return path
    if mode == "region" and region:
        x, y, w, h = (int(round(v)) for v in region)
        subprocess.run(["screencapture", "-x", "-t", "png", f"-R{x},{y},{w},{h}", path],
                       check=False, capture_output=True)
        if not os.path.exists(path):
            raise RuntimeError("Screenshot blocked – grant Screen Recording permission")
        return path
    wid = front_window_id()
    cmd = ["screencapture", "-x", "-o", "-t", "png"] + (["-l", str(wid)] if wid else []) + [path]
    subprocess.run(cmd, check=False, capture_output=True)
    if not os.path.exists(path):
        subprocess.run(["screencapture", "-x", "-t", "png", path], check=False, capture_output=True)
    if not os.path.exists(path):
        raise RuntimeError("Screenshot blocked – grant Screen Recording permission")
    return path


def ocr(image_path: str) -> str:
    """On-device text recognition with Apple's Vision framework (free, ~0.4s)."""
    import Vision
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(True)
    if hasattr(req, "setAutomaticallyDetectsLanguage_"):
        req.setAutomaticallyDetectsLanguage_(True)
    handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(
        NSURL.fileURLWithPath_(image_path), None)
    ok, _ = handler.performRequests_error_([req], None)
    if not ok:
        return ""
    obs = sorted(req.results() or [],
                 key=lambda o: (-round(o.boundingBox().origin.y, 2), o.boundingBox().origin.x))
    return "\n".join(o.topCandidates_(1)[0].string() for o in obs if o.topCandidates_(1))


LAST_OCR_PATH = os.path.expanduser("~/Library/Logs/TaskbarAssistant-last-ocr.txt")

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


def build_content(image_path: str, mode: str, question: str = "choice") -> tuple[list, str]:
    """Return (message content blocks, 'text' | 'image')."""
    if mode == "text" or (mode == "auto" and question != "define"):
        text = ocr(image_path)
        try:
            with open(LAST_OCR_PATH, "w") as f:
                f.write(f"mcq detected: {looks_like_mcq(text)}\n---\n{text}")
        except OSError:
            pass
        open_q = question in ("any", "auto") and len(text.strip()) >= 12 and _OPEN_Q.search(text)
        if mode == "text" or looks_like_mcq(text) or open_q:
            return [{"type": "text", "text": text[:6000]}], "text"
    subprocess.run(["sips", "-Z", str(MAX_IMAGE_PX), image_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}},
            {"type": "text", "text": "Define what is shown in this screenshot." if question == "define"
             else "Answer or define what is shown in this screenshot." if question == "auto"
             else "Answer the question in this screenshot."}], "image"


def ask_claude(content: list, model: str | None, effort: str, explain: bool = True,
               question: str = "auto") -> tuple[str, str, int, int, str]:
    """One lean Claude Code call. Returns (answer, why, input tokens, output tokens, kind).
    The answer is one letter, '?', or a short free-text answer / definition.
    kind is what was done: "choice", "any" (answered) or "define"; in auto mode Claude picks."""
    prompt = PROMPTS.get(question, PROMPTS["choice"])[0 if explain else 1]
    cmd = ([CLAUDE_BIN, *LEAN_FLAGS, "--system-prompt", prompt, "--effort", effort]
           + (["--model", model] if model else []))
    msg = {"type": "user", "message": {"role": "user", "content": content}}
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}  # force subscription
    out = subprocess.run(cmd, input=json.dumps(msg) + "\n", capture_output=True, text=True,
                         timeout=TIMEOUT_S, cwd=tempfile.gettempdir(), env=env)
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


class CapsLock:
    """Toggles the Caps Lock state (and so its light) through IOKit's HID system."""
    def __init__(self):
        self.conn = None
        self.cancel = threading.Event()
        self.lock = threading.Lock()

    def _open(self):
        if self.conn is not None:
            return self.conn
        u32 = ctypes.c_uint32
        io = ctypes.cdll.LoadLibrary(ctypes.util.find_library("IOKit"))
        libc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("c"))
        io.IOServiceMatching.restype = ctypes.c_void_p
        io.IOServiceMatching.argtypes = [ctypes.c_char_p]
        io.IOServiceGetMatchingService.restype = u32
        io.IOServiceGetMatchingService.argtypes = [u32, ctypes.c_void_p]
        io.IOServiceOpen.argtypes = [u32, u32, u32, ctypes.POINTER(u32)]
        io.IOObjectRelease.argtypes = [u32]
        io.IOHIDGetModifierLockState.argtypes = [u32, ctypes.c_int, ctypes.POINTER(ctypes.c_bool)]
        io.IOHIDSetModifierLockState.argtypes = [u32, ctypes.c_int, ctypes.c_bool]
        svc = io.IOServiceGetMatchingService(0, io.IOServiceMatching(b"IOHIDSystem"))
        if not svc:
            raise RuntimeError("IOHIDSystem not found")
        conn = u32()
        err = io.IOServiceOpen(svc, u32.in_dll(libc, "mach_task_self_").value, 1,  # param connect
                               ctypes.byref(conn))
        io.IOObjectRelease(svc)
        if err:
            raise RuntimeError(f"IOServiceOpen failed ({err})")
        self.io, self.conn = io, conn.value
        return self.conn

    def get(self) -> bool:
        st = ctypes.c_bool()
        self.io.IOHIDGetModifierLockState(self._open(), 1, ctypes.byref(st))  # 1 = Caps Lock
        return st.value

    def set(self, on: bool):
        self.io.IOHIDSetModifierLockState(self._open(), 1, on)

    def blink_letter(self, letter: str):
        """A=1 blink, B=2, ... ; '?' / '!' = one long blink. Runs in the background."""
        self.cancel.set()  # stop a blink that's still running
        threading.Thread(target=self._run, args=(letter,), daemon=True).start()

    def _run(self, letter):
        with self.lock:
            self.cancel.clear()
            try:
                self._open()
                orig = self.get()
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
                        self.set(not orig)   # flip the light from wherever it was
                        if self.cancel.wait(on_s):
                            return
                        self.set(orig)
                        if self.cancel.wait(off_s):
                            return
            finally:
                self.set(orig)  # always leave Caps Lock as the user had it


CAPS = CapsLock()


# ---- theme ----------------------------------------------------------------------
def rgba(r, g, b, a=1.0):
    return NSColor.colorWithSRGBRed_green_blue_alpha_(r / 255, g / 255, b / 255, a)


ACCENT = rgba(255, 184, 76)          # amber
ACCENT_HI = rgba(255, 206, 134)      # amber, hovered
ACCENT_2 = rgba(255, 130, 54)        # tile gradient end
ACCENT_INK = rgba(32, 21, 6)         # text drawn on amber
INK = rgba(255, 255, 255, 0.92)
INK_2 = rgba(255, 255, 255, 0.58)
INK_3 = rgba(255, 255, 255, 0.36)
TRACK = rgba(255, 255, 255, 0.06)
HOVER = rgba(255, 255, 255, 0.11)
HAIRLINE = rgba(255, 255, 255, 0.09)
PANEL_TINT = rgba(17, 17, 20, 0.80)
GOOD = rgba(96, 214, 142)
BAD = rgba(255, 102, 92)
WARN = rgba(255, 162, 70)
MEDIUM = 0.23
RADIUS = 16
MOD_GLYPHS = "⌃⌥⇧⌘"


def font(size, weight=0.0, mono=False, rounded=False):
    if mono:
        return NSFont.monospacedSystemFontOfSize_weight_(size, weight)
    f = NSFont.systemFontOfSize_weight_(size, weight)
    if rounded:
        d = f.fontDescriptor().fontDescriptorWithDesign_(NSFontDescriptorSystemDesignRounded)
        if d is not None:
            f = NSFont.fontWithDescriptor_size_(d, size) or f
    return f


def text_attrs(fnt, color, kern=None):
    a = {NSFontAttributeName: fnt, NSForegroundColorAttributeName: color}
    if kern:
        a[NSKernAttributeName] = kern
    return a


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


def _ns_rgba(color) -> tuple:
    c = color.colorUsingColorSpace_(NSColorSpace.sRGBColorSpace()) or color
    return (round(c.redComponent(), 3), round(c.greenComponent(), 3),
            round(c.blueComponent(), 3), round(c.alphaComponent(), 3))


def _math_attachment(tex, fnt, color, max_w):
    with _math_lock:
        r = _math_png(tex, round(fnt.pointSize() * 1.05, 1), _ns_rgba(color))
    if not r:
        return None
    png, depth = r
    img = NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(png, len(png)))
    if img is None:
        return None
    rep = img.representations()[0]
    w, h = rep.pixelsWide() / 2, rep.pixelsHigh() / 2
    scale = min(1.0, max_w / w) if max_w and w else 1.0  # shrink long formulas to fit
    w, h, depth = w * scale, h * scale, depth * scale
    img.setSize_((w, h))
    att = NSTextAttachment.alloc().init()
    att.setImage_(img)
    att.setBounds_(NSMakeRect(0, -depth, w, h))
    return NSAttributedString.attributedStringWithAttachment_(att)


def set_math_text(field, text, fnt, color, max_w=None, display=False):
    """Sets a label's text; $...$ parts are typeset (or shown as Unicode as a fallback).
    display=True draws fractions full size (\\dfrac), for the big answer line."""
    attrs = text_attrs(fnt, color)
    out = NSMutableAttributedString.alloc().init()
    pos = 0
    for m in _MATH_SPAN.finditer(text or ""):
        out.appendAttributedString_(
            NSAttributedString.alloc().initWithString_attributes_(text[pos:m.start()], attrs))
        tex = _math_src(m).strip()
        shown = re.sub(r"\\[td]?frac(?![a-z])", r"\\dfrac", tex) if display else tex
        piece = _math_attachment(shown, fnt, color, max_w)
        if piece is None:
            piece = NSAttributedString.alloc().initWithString_attributes_(
                _tex_unicode(tex).strip(), attrs)
        out.appendAttributedString_(piece)
        pos = m.end()
    out.appendAttributedString_(
        NSAttributedString.alloc().initWithString_attributes_((text or "")[pos:], attrs))
    field.setAllowsEditingTextAttributes_(True)  # needed for attachments to draw
    field.setAttributedStringValue_(out)


def draw_text(text, rect, fnt, color, align="center", pad=0, kern=None):
    s = NSString.stringWithString_(text)
    attrs = text_attrs(fnt, color, kern)
    sz = s.sizeWithAttributes_(attrs)
    if align == "left":
        x = rect.origin.x + pad
    elif align == "right":
        x = rect.origin.x + rect.size.width - pad - sz.width
    else:
        x = rect.origin.x + (rect.size.width - sz.width) / 2
    s.drawAtPoint_withAttributes_((x, rect.origin.y + (rect.size.height - sz.height) / 2), attrs)


def text_width(text, fnt):
    return NSString.stringWithString_(text).sizeWithAttributes_(text_attrs(fnt, INK)).width


def fill_round(rect, radius, color):
    color.set()
    NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, radius, radius).fill()


def rounded_mask(r):
    """Stretchable rounded-rect mask, so the blurred panel gets real rounded corners."""
    def draw(rect):
        NSColor.blackColor().set()
        NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(rect, r, r).fill()
        return True
    img = NSImage.imageWithSize_flipped_drawingHandler_((2 * r + 1, 2 * r + 1), False, draw)
    img.setCapInsets_((r, r, r, r))
    img.setResizingMode_(1)  # stretch
    return img


# ---- layout helpers ---------------------------------------------------------------
def label(text="", size=12, weight=0.0, color=INK, wrap=False, mono=False, rounded=False):
    f = NSTextField.wrappingLabelWithString_(text) if wrap else NSTextField.labelWithString_(text)
    f.setFont_(font(size, weight, mono, rounded))
    f.setTextColor_(color)
    return f


def set_caps(field, text, color=INK_3):
    field.setAttributedStringValue_(NSAttributedString.alloc().initWithString_attributes_(
        text, text_attrs(font(9.5, NSFontWeightSemibold), color, 1.1)))


def caps(text, color=INK_3):
    """Small, letter-spaced section label."""
    f = NSTextField.labelWithString_("")
    set_caps(f, text, color)
    return f


def vstack(views, spacing=8, align=NSLayoutAttributeLeading):
    s = NSStackView.stackViewWithViews_(views)
    s.setOrientation_(1)
    s.setAlignment_(align)
    s.setSpacing_(spacing)
    return s


def hstack(views, spacing=8, align=NSLayoutAttributeCenterY):
    s = NSStackView.stackViewWithViews_(views)
    s.setOrientation_(0)
    s.setAlignment_(align)
    s.setSpacing_(spacing)
    return s


def fixed_width(view, w):
    view.widthAnchor().constraintEqualToConstant_(w).setActive_(True)
    return view


def sized(view, w, h):
    fixed_width(view, w).heightAnchor().constraintEqualToConstant_(h).setActive_(True)
    return view


def spacer():
    return NSView.alloc().init()


def hairline(w):
    v = NSView.alloc().initWithFrame_(NSMakeRect(0, 0, w, 1))
    v.setWantsLayer_(True)
    v.layer().setBackgroundColor_(HAIRLINE.CGColor())
    return sized(v, w, 1)


def make(cls):
    return cls.alloc().initWithFrame_(NSMakeRect(0, 0, 10, 10))


# ---- custom controls --------------------------------------------------------------
class HoverView(NSView):
    """Base for the custom controls: hover tracking, pointer cursor, click -> clicked(pt)."""
    def initWithFrame_(self, frame):
        self = objc.super(HoverView, self).initWithFrame_(frame)
        if self is None:
            return None
        self.hoverPt = None
        self.active = True
        self.addTrackingArea_(NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            NSMakeRect(0, 0, 0, 0), 0x01 | 0x02 | 0x80 | 0x200, self, None))  # enter/exit, moved,
        return self                                                            # always, visible rect

    def acceptsFirstMouse_(self, event):
        return True

    def mouseEntered_(self, event):
        self.mouseMoved_(event)

    def mouseMoved_(self, event):
        self.hoverPt = self.convertPoint_fromView_(event.locationInWindow(), None)
        self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        self.hoverPt = None
        self.setNeedsDisplay_(True)

    def resetCursorRects(self):
        if self.active:
            self.addCursorRect_cursor_(self.bounds(), NSCursor.pointingHandCursor())

    def mouseDown_(self, event):
        if self.active:
            self.clicked(self.convertPoint_fromView_(event.locationInWindow(), None))

    @objc.python_method
    def clicked(self, pt):
        pass

    @objc.python_method
    def hovered(self):
        return self.hoverPt is not None and self.active

    @objc.python_method
    def set_active(self, on):
        self.active = on
        if self.window():
            self.window().invalidateCursorRectsForView_(self)
        self.setNeedsDisplay_(True)


class Pill(HoverView):
    """Rounded button. primary = amber fill. Optional right-aligned hint (e.g. the hotkey)."""
    @objc.python_method
    def setup(self, title, on_click, primary=False, hint=""):
        self.title, self.onClick, self.primary, self.hint = title, on_click, primary, hint
        return self

    @objc.python_method
    def set_title(self, title):
        self.title = title
        self.setNeedsDisplay_(True)

    @objc.python_method
    def set_hint(self, hint):
        self.hint = hint
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        b = self.bounds()
        if self.primary:
            fill_round(b, 10, ACCENT_HI if self.hovered() else ACCENT)
            ink, sub = ACCENT_INK, ACCENT_INK.colorWithAlphaComponent_(0.5)
        else:
            fill_round(b, 10, HOVER if self.hovered() else TRACK)
            ink, sub = (INK if self.active else INK_3), INK_3
        f = font(12.5, NSFontWeightSemibold if self.primary else MEDIUM, rounded=True)
        if self.hint:
            draw_text(self.title, b, f, ink, "left", 14)
            draw_text(self.hint, b, font(12.5, MEDIUM, rounded=True), sub, "right", 14)
        else:
            draw_text(self.title, b, f, ink)

    @objc.python_method
    def clicked(self, pt):
        self.onClick()


class Chips(HoverView):
    """Segmented picker: one rounded track, the chosen option filled amber."""
    @objc.python_method
    def setup(self, options, sel, on_pick):
        self.options, self.sel, self.onPick = list(options), sel, on_pick
        return self

    @objc.python_method
    def set_sel(self, i):
        self.sel = i
        self.setNeedsDisplay_(True)

    @objc.python_method
    def seg_rect(self, i):
        b, pad = self.bounds(), 3
        w = (b.size.width - 2 * pad) / len(self.options)
        return NSMakeRect(pad + i * w, pad, w, b.size.height - 2 * pad)

    @objc.python_method
    def index_at(self, pt):
        if pt is None:
            return None
        for i in range(len(self.options)):
            if NSPointInRect(pt, self.seg_rect(i)):
                return i
        return None

    def drawRect_(self, dirty):
        fill_round(self.bounds(), 9, TRACK)
        hov = self.index_at(self.hoverPt)
        for i, title in enumerate(self.options):
            r = self.seg_rect(i)
            chosen = i == self.sel
            if chosen:
                fill_round(r, 7, ACCENT)
            elif i == hov:
                fill_round(r, 7, HOVER)
            draw_text(title, r, font(11.5, NSFontWeightSemibold if chosen else MEDIUM, rounded=True),
                      ACCENT_INK if chosen else (INK if i == hov else INK_2))

    @objc.python_method
    def clicked(self, pt):
        i = self.index_at(pt)
        if i is not None and i != self.sel:
            self.set_sel(i)
            self.onPick(i)


# effort heat: one colour per detent, Low (warm yellow) -> Max (hot red)
HEAT = [(255, 216, 122), (255, 184, 76), (255, 148, 58), (255, 108, 56), (255, 66, 72)]


def heat(pos):
    """Colour at a fractional detent position (0 .. len(HEAT)-1)."""
    pos = max(0.0, min(pos, len(HEAT) - 1))
    i = min(int(pos), len(HEAT) - 2)
    t = pos - i
    r, g, b = (HEAT[i][k] + (HEAT[i + 1][k] - HEAT[i][k]) * t for k in range(3))
    return rgba(r, g, b)


class EffortSlider(HoverView):
    """Animated detent slider: drag or click, the knob glides and snaps, the track heats up."""
    @objc.python_method
    def setup(self, options, sel, on_pick):
        self.options, self.sel, self.onPick = list(options), sel, on_pick
        self.pos = self.target = float(sel)   # pos animates toward target
        self.dragging, self.phase, self.timer = False, 0.0, None
        self.grab = 0.0                       # 0..1, knob grows while held
        return self

    # geometry
    @objc.python_method
    def ends(self):
        w = self.bounds().size.width
        return 16.0, w - 16.0

    @objc.python_method
    def x_of(self, pos):
        x0, x1 = self.ends()
        return x0 + pos * (x1 - x0) / (len(self.options) - 1)

    @objc.python_method
    def pos_of(self, x):
        x0, x1 = self.ends()
        return max(0.0, min((x - x0) / (x1 - x0) * (len(self.options) - 1), len(self.options) - 1.0))

    # animation
    @objc.python_method
    def animate(self):
        if self.timer is None:
            self.timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
                1 / 60, self, "tick:", None, True)
            NSRunLoop.currentRunLoop().addTimer_forMode_(self.timer, NSRunLoopCommonModes)

    def tick_(self, timer):
        self.phase = (self.phase + 1 / 60 / 1.4) % 1.0
        if not self.dragging:
            self.pos += (self.target - self.pos) * 0.22       # ease out toward the detent
        self.grab += ((1.0 if self.dragging else 0.0) - self.grab) * 0.25
        self.setNeedsDisplay_(True)
        settled = abs(self.target - self.pos) < 0.002 and self.grab < 0.01
        if settled and not self.dragging and self.hoverPt is None:
            self.pos, self.grab = self.target, 0.0
            self.timer.invalidate()
            self.timer = None

    def mouseEntered_(self, event):
        objc.super(EffortSlider, self).mouseEntered_(event)
        self.animate()

    def mouseDown_(self, event):
        self.dragging = True
        self.pos = self.pos_of(self.convertPoint_fromView_(event.locationInWindow(), None).x)
        self.animate()

    def mouseDragged_(self, event):
        self.pos = self.pos_of(self.convertPoint_fromView_(event.locationInWindow(), None).x)
        self.setNeedsDisplay_(True)

    def mouseUp_(self, event):
        self.dragging = False
        self.target = float(round(self.pos))
        new = int(self.target)
        if new != self.sel:
            self.sel = new
            self.onPick(new)
        self.animate()

    # drawing
    def drawRect_(self, dirty):
        b = self.bounds()
        h = b.size.height
        x0, x1 = self.ends()
        cy = h - 18                      # track centre line
        th = 6                           # track thickness
        kx = self.x_of(self.pos)
        live = self.hoverPt is not None or self.dragging
        hot = heat(self.pos)

        # track background + heated fill
        fill_round(NSMakeRect(x0 - 3, cy - th / 2, x1 - x0 + 6, th), th / 2, TRACK)
        fill_rect = NSMakeRect(x0 - 3, cy - th / 2, max(th, kx - x0 + 3), th)
        fill_path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(fill_rect, th / 2, th / 2)
        NSGradient.alloc().initWithStartingColor_endingColor_(heat(0), hot) \
            .drawInBezierPath_angle_(fill_path, 0)
        if live:  # a light band sweeping along the filled part
            NSGraphicsContext.saveGraphicsState()
            fill_path.addClip()
            band = 46
            bx = x0 - band + self.phase * (kx - x0 + 2 * band)
            NSGradient.alloc().initWithColors_([rgba(255, 255, 255, 0), rgba(255, 255, 255, 0.55),
                                                rgba(255, 255, 255, 0)]) \
                .drawInRect_angle_(NSMakeRect(bx, cy - th, band, 2 * th), 0)
            NSGraphicsContext.restoreGraphicsState()

        # detent dots + labels
        lf = font(10.5, MEDIUM, rounded=True)
        lb = font(10.5, NSFontWeightBold, rounded=True)
        for i, name in enumerate(self.options):
            x = self.x_of(i)
            lit = i <= self.pos + 0.01
            (rgba(30, 20, 6, 0.55) if lit else rgba(255, 255, 255, 0.22)).set()
            NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(x - 1.5, cy - 1.5, 3, 3)).fill()
            near = max(0.0, 1.0 - abs(self.pos - i))       # 1 at the knob, fading to 0
            color = heat(i).colorWithAlphaComponent_(0.45 + 0.55 * near) if near > 0.02 else INK_3
            draw_text(name, NSMakeRect(x - 30, 0, 60, 16), lb if near > 0.5 else lf, color)

        # knob: glow grows with effort (and pulses while hovered), white face, heated ring
        level = self.pos / (len(self.options) - 1)
        pulse = (math.sin(self.phase * 2 * math.pi) + 1) / 2 if live else 0.0
        r = 9 + 2 * self.grab
        NSGraphicsContext.saveGraphicsState()
        glow = NSShadow.alloc().init()
        glow.setShadowColor_(hot.colorWithAlphaComponent_(0.55 + 0.35 * level))
        glow.setShadowBlurRadius_(5 + 9 * level + 4 * pulse)
        glow.setShadowOffset_((0, 0))
        glow.set()
        hot.set()
        NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(kx - r, cy - r, 2 * r, 2 * r)).fill()
        NSGraphicsContext.restoreGraphicsState()
        ri = r - 3
        rgba(255, 255, 255, 0.96).set()
        NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(kx - ri, cy - ri, 2 * ri, 2 * ri)).fill()
        hot.set()
        NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(kx - 2.5, cy - 2.5, 5, 5)).fill()


class ToggleRow(HoverView):
    """Full-width row: title + hint on the left, switch on the right; click anywhere."""
    @objc.python_method
    def setup(self, title, hint, on, on_change):
        self.title, self.hint, self.on, self.onChange = title, hint, on, on_change
        return self

    @objc.python_method
    def set_hint(self, hint):
        self.hint = hint
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        b = self.bounds()
        w, h = b.size.width, b.size.height
        if self.hovered():
            fill_round(b, 10, TRACK)
        draw_text(self.title, NSMakeRect(0, h / 2, w - 60, h / 2 - 5),
                  font(12.5, MEDIUM, rounded=True), INK, "left", 10)
        draw_text(self.hint, NSMakeRect(0, 5, w - 60, h / 2 - 5), font(11), INK_3, "left", 10)
        sw, sh = 34, 20
        x, y = w - 10 - sw, (h - sh) / 2
        fill_round(NSMakeRect(x, y, sw, sh), sh / 2, ACCENT if self.on else rgba(255, 255, 255, 0.16))
        NSColor.whiteColor().set()
        kx = x + sw - sh + 2 if self.on else x + 2
        NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(kx, y + 2, sh - 4, sh - 4)).fill()

    @objc.python_method
    def clicked(self, pt):
        self.on = not self.on
        self.setNeedsDisplay_(True)
        self.onChange(self.on)


class Disclosure(HoverView):
    """'▸ SETTINGS' header with a one-line summary of the current choices."""
    @objc.python_method
    def setup(self, expanded, on_toggle):
        self.expanded, self.onToggle, self.summary = expanded, on_toggle, ""
        return self

    @objc.python_method
    def set_summary(self, text):
        self.summary = text
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        b = self.bounds()
        if self.hovered():
            fill_round(b, 8, TRACK)
        draw_text(("▾  " if self.expanded else "▸  ") + "SETTINGS", b,
                  font(10, NSFontWeightSemibold), INK if self.hovered() else INK_2, "left", 8, 1.1)
        draw_text(self.summary, b, font(11, rounded=True), INK_3, "right", 8)

    @objc.python_method
    def clicked(self, pt):
        self.expanded = not self.expanded
        self.setNeedsDisplay_(True)
        self.onToggle(self.expanded)


class KeyCaps(NSView):
    """Hotkey drawn as keyboard keys, or a message while recording."""
    def initWithFrame_(self, frame):
        self = objc.super(KeyCaps, self).initWithFrame_(frame)
        if self is None:
            return None
        self.keys, self.message, self.msgColor = [], None, INK_2
        return self

    @objc.python_method
    def set_keys(self, keys):
        self.keys, self.message = keys, None
        self.setNeedsDisplay_(True)

    @objc.python_method
    def set_message(self, text, color):
        self.message, self.msgColor = text, color
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        b = self.bounds()
        if self.message:
            draw_text(self.message, b, font(12, MEDIUM, rounded=True), self.msgColor, "left", 2)
            return
        f = font(12, MEDIUM, rounded=True)
        x, h = 0, b.size.height
        for k in self.keys:
            w = text_width(k, f) + 18
            fill_round(NSMakeRect(x, 1, w, h - 3), 6, rgba(0, 0, 0, 0.45))      # key edge
            fill_round(NSMakeRect(x, 3, w, h - 4), 6, rgba(255, 255, 255, 0.12))  # key top
            draw_text(k, NSMakeRect(x, 3, w, h - 4), f, INK)
            x += w + 6


class AnswerTile(NSView):
    """The big answer letter. Dots under it = how many times the Caps Lock light blinks."""
    def initWithFrame_(self, frame):
        self = objc.super(AnswerTile, self).initWithFrame_(frame)
        if self is None:
            return None
        self.letter, self.mode = "–", "idle"
        return self

    @objc.python_method
    def update_tile(self, letter, mode):
        self.letter, self.mode = letter, mode
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        b = self.bounds()
        path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(b, 18, 18)
        if self.mode == "answer":
            NSGradient.alloc().initWithStartingColor_endingColor_(ACCENT, ACCENT_2) \
                .drawInBezierPath_angle_(path, -90)
            ink = ACCENT_INK
        else:
            (rgba(255, 102, 92, 0.16) if self.mode == "error" else TRACK).set()
            path.fill()
            HAIRLINE.set()
            path.stroke()
            ink = BAD if self.mode == "error" else (INK_2 if self.mode == "busy" else INK_3)
        one = len(self.letter) == 1
        dots = ord(self.letter) - 64 if self.mode == "answer" and one and "A" <= self.letter <= "H" else 0
        lift = 5 if dots else 0
        text, size = self.letter, 40
        if not one:  # free-text answer: shrink to fit, or show ✓ if it's too long
            while size > 18 and text_width(text, font(size, 0.56, rounded=True)) > b.size.width - 12:
                size -= 2
            if text_width(text, font(size, 0.56, rounded=True)) > b.size.width - 12:
                text, size = "✓", 36
        draw_text(text, NSMakeRect(0, lift, b.size.width, b.size.height),
                  font(size, 0.56, rounded=True), ink)
        if dots:
            d, gap = 4, 4
            x = (b.size.width - (dots * d + (dots - 1) * gap)) / 2
            ink.colorWithAlphaComponent_(0.55).set()
            for i in range(dots):
                NSBezierPath.bezierPathWithOvalInRect_(NSMakeRect(x + i * (d + gap), 10, d, d)).fill()


class HistoryRow(NSView):
    def initWithFrame_(self, frame):
        self = objc.super(HistoryRow, self).initWithFrame_(frame)
        if self is None:
            return None
        self.entry = None
        return self

    @objc.python_method
    def set_entry(self, entry):
        self.entry = entry
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        h = self.entry
        if not h:
            return
        b = self.bounds()
        bf = font(11, NSFontWeightBold, mono=True)
        ans = latex_to_unicode(h["letter"])
        ans = ans if len(ans) <= 12 else ans[:11] + "…"
        bw = max(20, text_width(ans, bf) + 12)
        badge = NSMakeRect(0, (b.size.height - 20) / 2, bw, 20)
        fill_round(badge, 6, ACCENT.colorWithAlphaComponent_(0.16))
        draw_text(ans, badge, bf, ACCENT)
        draw_text(f"{h['in']:,} in · {h['out']:,} out", b, font(10.5, mono=True), INK_2,
                  "left", bw + 10)
        draw_text(f"{h['secs']:.1f}s · {h['sent']} · {h['when']}", b, font(10.5, mono=True),
                  INK_3, "right")


class KeyPanel(NSPanel):
    """Borderless panels can't take keyboard focus by default; we want Esc / Return."""
    def canBecomeKeyWindow(self):
        return True


# ---- app controller -------------------------------------------------------------
class KeyWindow(NSWindow):
    """Borderless windows can't take keyboard focus by default; we need Esc."""
    def canBecomeKeyWindow(self):
        return True


class RegionView(NSView):
    """Full-screen dimmed overlay: drag a box, release to save, Esc to cancel."""
    def initWithFrame_(self, frame):
        self = objc.super(RegionView, self).initWithFrame_(frame)
        self.start = self.cur = None
        self.onDone = None
        return self

    def acceptsFirstResponder(self):
        return True

    def acceptsFirstMouse_(self, event):
        return True

    def resetCursorRects(self):
        self.addCursorRect_cursor_(self.bounds(), NSCursor.crosshairCursor())

    @objc.python_method
    def selRect(self):
        if not self.start or not self.cur:
            return None
        (x1, y1), (x2, y2) = self.start, self.cur
        return NSMakeRect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))

    def drawRect_(self, dirty):
        NSColor.colorWithCalibratedWhite_alpha_(0, 0.35).set()
        NSRectFill(self.bounds())
        r = self.selRect()
        if r:
            NSColor.clearColor().set()
            NSRectFillUsingOperation(r, NSCompositingOperationClear)
            NSColor.controlAccentColor().set()
            path = NSBezierPath.bezierPathWithRect_(r)
            path.setLineWidth_(2)
            path.stroke()
        hint = NSString.stringWithString_(
            "Drag a box around where the question + answers appear  ·  Esc to cancel")
        attrs = {NSFontAttributeName: NSFont.systemFontOfSize_weight_(15, NSFontWeightSemibold),
                 NSForegroundColorAttributeName: NSColor.whiteColor()}
        size = hint.sizeWithAttributes_(attrs)
        b = self.bounds()
        hint.drawAtPoint_withAttributes_(((b.size.width - size.width) / 2, b.size.height - 90), attrs)

    def mouseDown_(self, event):
        p = event.locationInWindow()
        self.start = self.cur = (p.x, p.y)
        self.setNeedsDisplay_(True)

    def mouseDragged_(self, event):
        p = event.locationInWindow()
        self.cur = (p.x, p.y)
        self.setNeedsDisplay_(True)

    def mouseUp_(self, event):
        r = self.selRect()
        if r and r.size.width > 20 and r.size.height > 20:
            self.onDone(self.window().convertRectToScreen_(r))
        else:
            self.start = self.cur = None
            self.setNeedsDisplay_(True)

    def keyDown_(self, event):
        if event.keyCode() == 53:  # Esc
            self.onDone(None)


class Controller(NSObject):
    def init(self):
        self = objc.super(Controller, self).init()
        self.settings = load_settings()
        self.workdir = tempfile.mkdtemp(prefix="taskbar-assistant-")
        self.busy = threading.Lock()
        self.pressed = set()
        self.recording = False
        self.recorded = {}
        self.history = []          # newest first: dicts with letter/in/out/secs/sent/when
        self.total_in = self.total_out = 0
        self.panelGen = 0          # bumps on every show/hide so a stale fade-out can't hide it

        self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(-1)
        btn = self.item.button()
        btn.setTitle_(IDLE_ICON)
        btn.setFont_(NSFont.monospacedDigitSystemFontOfSize_weight_(13, NSFontWeightSemibold))
        btn.setTarget_(self)
        btn.setAction_("togglePanel:")
        self.preview = None        # (answer, reason) shown when hovering the icon
        btn.addTrackingArea_(NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            NSMakeRect(0, 0, 0, 0), 0x01 | 0x80 | 0x200, self, None))  # enter/exit, always, visible rect

        self.buildWindow()
        self.buildPreview()
        NSEvent.addGlobalMonitorForEventsMatchingMask_handler_(
            (1 << 1) | (1 << 3), self.outsideClick)          # left / right click in other apps
        NSEvent.addLocalMonitorForEventsMatchingMask_handler_(1 << 10, self.localKey)  # key down

        keyboard.Listener(on_press=self.onPress, on_release=self.onRelease).start()
        self.cornerSince = None    # when the mouse entered an active corner
        self.cornerArmed = True    # False after firing, until the mouse moves away
        self.cornerTimer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            CORNER_POLL, self, "pollCorner:", None, True)
        NSRunLoop.currentRunLoop().addTimer_forMode_(self.cornerTimer, NSRunLoopCommonModes)
        self.renderHistory()
        self.showIdle()
        return self

    # -- panel window -------------------------------------------------------------
    @objc.python_method
    def buildWindow(self):
        root = self.buildPanel()
        win = KeyPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, PANEL_W, 400), 1 << 7, 2, False)  # borderless + non-activating
        win.setLevel_(101)  # above other windows, like a menu
        win.setOpaque_(False)
        win.setBackgroundColor_(NSColor.clearColor())
        win.setHasShadow_(True)
        win.setHidesOnDeactivate_(False)
        win.setReleasedWhenClosed_(False)
        win.setAcceptsMouseMovedEvents_(True)
        win.setCollectionBehavior_((1 << 0) | (1 << 8))  # all spaces + over full-screen apps
        win.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua"))

        fx = NSVisualEffectView.alloc().initWithFrame_(NSMakeRect(0, 0, PANEL_W, 400))
        fx.setMaterial_(13)       # HUD
        fx.setBlendingMode_(0)    # blur what's behind the window
        fx.setState_(1)           # always active
        fx.setMaskImage_(rounded_mask(RADIUS))
        win.setContentView_(fx)

        fx.addSubview_(root)
        root.setTranslatesAutoresizingMaskIntoConstraints_(False)
        root.topAnchor().constraintEqualToAnchor_(fx.topAnchor()).setActive_(True)
        root.leadingAnchor().constraintEqualToAnchor_(fx.leadingAnchor()).setActive_(True)
        self.panel = win

    @objc.python_method
    def buildPreview(self):
        """Small read-only bubble with the answer + reasoning, shown while hovering the icon."""
        pad, inner = 12, PREVIEW_W - 24
        self.prevAnswer = label("", 15, NSFontWeightSemibold, ACCENT, wrap=True, rounded=True)
        self.prevWhy = label("", 12, color=INK, wrap=True)
        for lab in (self.prevAnswer, self.prevWhy):
            lab.setPreferredMaxLayoutWidth_(inner)
            fixed_width(lab, inner)
        self.prevRoot = vstack([self.prevAnswer, self.prevWhy], 6)
        self.prevRoot.setEdgeInsets_((pad, pad, pad, pad))
        fixed_width(self.prevRoot, PREVIEW_W)
        self.prevRoot.setWantsLayer_(True)
        layer = self.prevRoot.layer()
        layer.setBackgroundColor_(PANEL_TINT.CGColor())
        layer.setCornerRadius_(12)
        layer.setBorderWidth_(1)
        layer.setBorderColor_(HAIRLINE.CGColor())

        win = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, PREVIEW_W, 60), 1 << 7, 2, False)
        win.setLevel_(101)
        win.setOpaque_(False)
        win.setBackgroundColor_(NSColor.clearColor())
        win.setHasShadow_(True)
        win.setIgnoresMouseEvents_(True)
        win.setHidesOnDeactivate_(False)
        win.setReleasedWhenClosed_(False)
        win.setCollectionBehavior_((1 << 0) | (1 << 8))
        win.setAppearance_(NSAppearance.appearanceNamed_("NSAppearanceNameDarkAqua"))
        fx = NSVisualEffectView.alloc().initWithFrame_(NSMakeRect(0, 0, PREVIEW_W, 60))
        fx.setMaterial_(13)
        fx.setBlendingMode_(0)
        fx.setState_(1)
        fx.setMaskImage_(rounded_mask(12))
        win.setContentView_(fx)
        fx.addSubview_(self.prevRoot)
        self.prevRoot.setTranslatesAutoresizingMaskIntoConstraints_(False)
        self.prevRoot.topAnchor().constraintEqualToAnchor_(fx.topAnchor()).setActive_(True)
        self.prevRoot.leadingAnchor().constraintEqualToAnchor_(fx.leadingAnchor()).setActive_(True)
        self.previewWin = win

    def mouseEntered_(self, event):
        if not self.preview or self.panel.isVisible():
            return
        answer, why = self.preview
        set_math_text(self.prevAnswer, answer, self.prevAnswer.font(), ACCENT, PREVIEW_W - 32,
                      display=True)
        set_math_text(self.prevWhy, why, self.prevWhy.font(), INK, PREVIEW_W - 32)
        self.prevWhy.setHidden_(not why)
        self.prevRoot.layoutSubtreeIfNeeded()
        self.previewWin.setFrame_display_(self.anchorFrame(self.prevRoot.fittingSize()), True)
        self.previewWin.setAlphaValue_(0.0)
        self.previewWin.orderFront_(None)
        self.previewWin.invalidateShadow()

        def changes(ctx):
            ctx.setDuration_(0.12)
            self.previewWin.animator().setAlphaValue_(1.0)
        NSAnimationContext.runAnimationGroup_completionHandler_(changes, None)

    def mouseExited_(self, event):
        self.hidePreview()

    @objc.python_method
    def hidePreview(self):
        self.previewWin.orderOut_(None)

    @objc.python_method
    def buildPanel(self):
        pad = 16
        inner = PANEL_W - 2 * pad

        # header: name + status dot
        title = label("Taskbar Assistant", 13.5, NSFontWeightBold, INK, rounded=True)
        self.statusDot = label("●", 8, color=GOOD)
        self.statusLabel = label("Ready", 11, MEDIUM, INK_2, rounded=True)
        header = fixed_width(hstack([title, spacer(), self.statusDot, self.statusLabel], 5), inner)

        # answer card
        self.tile = sized(make(AnswerTile), 76, 76)
        tw = inner - 76 - 14
        self.whyLabel = label("", 12.5, color=INK, wrap=True)
        self.whyLabel.setPreferredMaxLayoutWidth_(tw)
        fixed_width(self.whyLabel, tw)
        self.metaLabel = label("", 10, color=INK_3, mono=True)
        self.answerLabel = label("", 16, NSFontWeightSemibold, ACCENT, wrap=True, rounded=True)
        self.answerLabel.setPreferredMaxLayoutWidth_(tw)
        fixed_width(self.answerLabel, tw)
        self.answerLabel.setHidden_(True)
        card = hstack([self.tile, vstack([self.answerLabel, self.whyLabel, self.metaLabel], 6)], 14,
                      NSLayoutAttributeTop)

        # main actions
        self.captureBtn = sized(make(Pill).setup("Capture now", lambda: self.captureNow_(None),
                                                 primary=True), inner - 78, 36)
        quit_ = sized(make(Pill).setup("Quit", lambda: self.quitApp_(None)), 70, 36)
        actions = hstack([self.captureBtn, quit_], 8)

        # permission warning (hidden when all good)
        self.permLabel = label("", 11, MEDIUM, WARN, wrap=True)
        self.permLabel.setPreferredMaxLayoutWidth_(inner - 120)
        fixed_width(self.permLabel, inner - 120)
        self.permRow = hstack([self.permLabel, sized(make(Pill).setup(
            "Open Settings", lambda: self.openPrivacy_(None)), 112, 30)], 8)

        # recent sends
        self.totalLabel = label("", 10, color=INK_3, mono=True)
        histHeader = fixed_width(hstack([caps("RECENT"), spacer(), self.totalLabel]), inner)
        self.histRows = [sized(make(HistoryRow), inner, 22) for _ in range(HISTORY_ROWS)]
        self.histSection = vstack([histHeader, *self.histRows], 4)

        # settings (collapsible)
        s = self.settings
        self.disclosure = sized(make(Disclosure).setup(s["settings_open"], self.toggleSettings),
                                inner, 28)
        mv, ev, sv = list(MODELS.values()), list(EFFORTS.values()), list(SEND_MODES.values())
        qv = list(QUESTION_MODES.values())
        self.questionChips = sized(make(Chips).setup(
            QUESTION_SHORT, qv.index(s["question"]) if s["question"] in qv else 0,
            self.questionPicked), inner, 30)
        self.modelChips = sized(make(Chips).setup(
            list(MODELS), mv.index(s["model"]) if s["model"] in mv else 0, self.modelPicked), inner, 30)
        self.effortSlider = sized(make(EffortSlider).setup(
            list(EFFORTS), ev.index(s["effort"]) if s["effort"] in ev else 0, self.effortPicked),
            inner, 44)
        self.captureCaps = caps("CAPTURE")
        self.captureChips = sized(make(Chips).setup(CAPTURE_SHORT, 0, self.capturePicked),
                                  inner - 92, 30)
        setArea = sized(make(Pill).setup("Set area…", lambda: self.setArea_(None)), 84, 30)
        self.sendChips = sized(make(Chips).setup(
            SEND_SHORT, sv.index(s["send_mode"]) if s["send_mode"] in sv else 0, self.sendPicked),
            inner, 30)
        self.explainRow = sized(make(ToggleRow).setup("Explain", "", s["explain"],
                                                      self.explainToggled), inner, 44)
        self.capsRow = sized(make(ToggleRow).setup(
            "Caps Lock blink", "The light blinks the answer: A=1, B=2, C=3…", s["caps_blink"],
            self.capsToggled), inner, 44)
        tv = list(TRIGGER_MODES.values())
        self.triggerChips = sized(make(Chips).setup(
            list(TRIGGER_MODES), tv.index(s["trigger"]) if s["trigger"] in tv else 0,
            self.triggerPicked), inner, 30)
        self.keycaps = sized(make(KeyCaps), inner - 92, 28)
        self.recordBtn = sized(make(Pill).setup("Record…", lambda: self.recordHotkey_(None)), 84, 30)

        def field(cap, view):
            return vstack([cap if not isinstance(cap, str) else caps(cap), view], 7)
        self.settingsBox = vstack([
            field("QUESTIONS", self.questionChips),
            field("MODEL", self.modelChips),
            field("EFFORT", self.effortSlider),
            field(self.captureCaps, hstack([self.captureChips, setArea], 8)),
            field("SEND AS", self.sendChips),
            vstack([self.explainRow, self.capsRow], 2),
            field("ACTIVATE WITH", self.triggerChips),
            field("HOTKEY", hstack([self.keycaps, self.recordBtn], 8)),
        ], 14)
        self.settingsBox.setHidden_(not s["settings_open"])
        self.updateExplainHint()
        self.syncCapture()
        self.syncHotkey()

        self.histSep = hairline(inner)
        self.root = vstack([header, card, self.permRow, actions, self.histSep, self.histSection,
                            hairline(inner), self.disclosure, self.settingsBox], 14)
        self.root.setEdgeInsets_((pad, pad, pad, pad))
        fixed_width(self.root, PANEL_W)
        self.root.setWantsLayer_(True)
        layer = self.root.layer()
        layer.setBackgroundColor_(PANEL_TINT.CGColor())
        layer.setCornerRadius_(RADIUS)
        layer.setBorderWidth_(1)
        layer.setBorderColor_(HAIRLINE.CGColor())
        return self.root

    @objc.python_method
    def anchorFrame(self, size):
        """Frame just under the menu bar icon, kept on screen."""
        btn = self.item.button()
        bwin = btn.window()
        r = bwin.convertRectToScreen_(btn.convertRect_toView_(btn.bounds(), None))
        vf = (bwin.screen() or NSScreen.mainScreen()).visibleFrame()
        x = r.origin.x + r.size.width / 2 - size.width / 2
        x = max(vf.origin.x + 8, min(x, vf.origin.x + vf.size.width - size.width - 8))
        top = r.origin.y - 6
        return NSMakeRect(x, top - size.height, size.width, size.height)

    @objc.python_method
    def resizePanel(self):
        self.root.layoutSubtreeIfNeeded()
        size = self.root.fittingSize()
        if not self.panel.isVisible():
            return
        f = self.panel.frame()
        top = f.origin.y + f.size.height
        self.panel.setFrame_display_(NSMakeRect(f.origin.x, top - size.height,
                                                size.width, size.height), True)
        self.panel.invalidateShadow()

    @objc.python_method
    def showPanel(self):
        self.hidePreview()
        self.refreshPermissions()
        self.panelGen += 1
        self.root.layoutSubtreeIfNeeded()
        target = self.anchorFrame(self.root.fittingSize())
        start = NSMakeRect(target.origin.x, target.origin.y + 6, target.size.width,
                           target.size.height)
        self.panel.setFrame_display_(start, True)
        self.panel.setAlphaValue_(0.0)
        self.panel.makeKeyAndOrderFront_(None)
        self.panel.invalidateShadow()

        def changes(ctx):
            ctx.setDuration_(0.16)
            self.panel.animator().setAlphaValue_(1.0)
            self.panel.animator().setFrame_display_(target, True)
        NSAnimationContext.runAnimationGroup_completionHandler_(changes, None)

    @objc.python_method
    def hidePanel(self):
        if not self.panel.isVisible():
            return
        self.panelGen += 1
        gen = self.panelGen

        def changes(ctx):
            ctx.setDuration_(0.1)
            self.panel.animator().setAlphaValue_(0.0)

        def done():
            if gen == self.panelGen:
                self.panel.orderOut_(None)
        NSAnimationContext.runAnimationGroup_completionHandler_(changes, done)

    def togglePanel_(self, sender):
        if self.panel.isVisible() and self.panel.alphaValue() > 0.5:
            self.hidePanel()
        else:
            self.showPanel()

    @objc.python_method
    def outsideClick(self, event):
        self.hidePanel()

    @objc.python_method
    def localKey(self, event):
        if self.recording or event.window() is None or event.window() != self.panel:
            return event
        if event.keyCode() == 53:            # Esc
            self.hidePanel()
            return None
        if event.keyCode() in (36, 76):      # Return / Enter
            self.captureNow_(None)
            return None
        return event

    @objc.python_method
    def toggleSettings(self, expanded):
        self.settingsBox.setHidden_(not expanded)
        self.save(settings_open=expanded)
        self.resizePanel()

    @objc.python_method
    def refreshPermissions(self):
        from ApplicationServices import AXIsProcessTrusted
        import Quartz
        missing = []
        if not AXIsProcessTrusted():
            missing.append("Accessibility (hotkey)")
        if not Quartz.CGPreflightScreenCaptureAccess():
            missing.append("Screen Recording")
        self.permRow.setHidden_(not missing)
        self.permLabel.setStringValue_("⚠︎ Needs " + " + ".join(missing) if missing else "")

    @objc.python_method
    def renderHistory(self):
        empty = not self.history
        self.histSection.setHidden_(empty)
        self.histSep.setHidden_(empty)
        for i, row in enumerate(self.histRows):
            if i < len(self.history):
                row.set_entry(self.history[i])
                row.setHidden_(False)
            else:
                row.setHidden_(True)
        n = len(self.history)
        self.totalLabel.setStringValue_(
            f"{n} send{'s' if n != 1 else ''} · {self.total_in + self.total_out:,} tok")

    # -- state display ------------------------------------------------------------
    @objc.python_method
    def setStatus(self, text, color):
        self.statusLabel.setStringValue_(text)
        self.statusDot.setTextColor_(color)

    @objc.python_method
    def showIdle(self):
        self.item.button().setTitle_(IDLE_ICON)
        self.setStatus("Ready", GOOD)
        self.tile.update_tile("–", "idle")
        self.answerLabel.setHidden_(True)
        self.whyLabel.setStringValue_(f"{self.triggerHint()} to capture the front window.")
        self.metaLabel.setStringValue_("")
        self.resizePanel()

    @objc.python_method
    def showBusy(self, status):
        self.item.button().setTitle_("…")
        self.setStatus(status, ACCENT)
        self.tile.update_tile("…", "busy")

    @objc.python_method
    def showAnswer(self, letter, why, meta, entry=None, kind="choice"):
        if entry:
            self.history.insert(0, entry)
            del self.history[HISTORY_ROWS:]
            self.total_in += entry["in"]
            self.total_out += entry["out"]
            self.renderHistory()
        bar = latex_to_unicode(letter)  # the menu bar is one line of plain text
        self.item.button().setTitle_(bar if len(bar) <= MENU_BAR_MAX
                                     else bar[:MENU_BAR_MAX - 1].rstrip() + "…")
        self.setStatus("Done", GOOD)
        self.tile.update_tile("i" if kind == "define" else letter, "answer")
        set_math_text(self.answerLabel, letter, self.answerLabel.font(), ACCENT,
                      PANEL_W - 48, display=True)
        self.answerLabel.setHidden_(len(letter) == 1)
        set_math_text(self.whyLabel, why, self.whyLabel.font(), INK, PANEL_W - 48)
        self.metaLabel.setStringValue_(meta)
        self.preview = (letter, why)
        self.resizePanel()

    @objc.python_method
    def showError(self, msg):
        self.item.button().setTitle_("!")
        self.setStatus("Error", BAD)
        self.tile.update_tile("!", "error")
        self.answerLabel.setHidden_(True)
        self.whyLabel.setStringValue_(msg)
        self.metaLabel.setStringValue_("")
        self.preview = ("Error", msg)
        self.resizePanel()

    # -- settings actions -----------------------------------------------------------
    @objc.python_method
    def save(self, **kw):
        self.settings.update(kw)
        save_settings(self.settings)
        self.updateSummary()

    @objc.python_method
    def updateSummary(self):
        s = self.settings
        model = next(k for k, v in MODELS.items() if v == s["model"])
        effort = next((k for k, v in EFFORTS.items() if v == s["effort"]), s["effort"])
        cap = CAPTURE_SHORT[list(CAPTURE_MODES.values()).index(s["capture"])]
        tag = QUESTION_TAGS.get(s["question"])
        corner = {"left": "↙", "right": "↘", "both": "↙↘"}.get(s["trigger"])
        bits = (([tag.capitalize()] if tag else []) + [model, effort, cap]
                + ([corner] if corner else [])
                + (["Caps"] if s["caps_blink"] else []))
        self.disclosure.set_summary(" · ".join(bits))

    @objc.python_method
    def triggerHint(self):
        return {"left": "Move the mouse into the bottom-left corner",
                "right": "Move the mouse into the bottom-right corner",
                "both": "Move the mouse into a bottom corner"}.get(
            self.settings["trigger"], f"Hold {self.settings['hotkey_label']}")

    @objc.python_method
    def triggerPicked(self, i):
        self.save(trigger=list(TRIGGER_MODES.values())[i])
        self.cornerSince, self.cornerArmed = None, True
        if self.tile.mode == "idle":
            self.showIdle()

    @objc.python_method
    def questionPicked(self, i):
        self.save(question=list(QUESTION_MODES.values())[i])

    @objc.python_method
    def modelPicked(self, i):
        self.save(model=list(MODELS.values())[i])

    @objc.python_method
    def effortPicked(self, i):
        self.save(effort=list(EFFORTS.values())[i])

    @objc.python_method
    def sendPicked(self, i):
        self.save(send_mode=list(SEND_MODES.values())[i])

    @objc.python_method
    def syncCapture(self):
        cm = list(CAPTURE_MODES.values())
        mode = self.settings["capture"]
        if mode == "region" and not self.settings["region"]:
            mode = "window"
        self.captureChips.set_sel(cm.index(mode) if mode in cm else 0)
        reg = self.settings["region"]
        set_caps(self.captureCaps, f"CAPTURE   ·   SAVED AREA {int(reg[2])}×{int(reg[3])}"
                 if reg else "CAPTURE")
        self.updateSummary()

    @objc.python_method
    def capturePicked(self, i):
        mode = list(CAPTURE_MODES.values())[i]
        if mode == "region" and not self.settings["region"]:
            self.setArea_(None)  # nothing saved yet -> draw one now
            return
        self.save(capture=mode)

    def setArea_(self, sender):
        self.hidePanel()
        mouse = NSEvent.mouseLocation()
        screen = next((sc for sc in NSScreen.screens()
                       if NSPointInRect(mouse, sc.frame())), NSScreen.mainScreen())
        win = KeyWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            screen.frame(), 0, 2, False)  # borderless, buffered
        win.setLevel_(1000)  # above everything
        win.setOpaque_(False)
        win.setBackgroundColor_(NSColor.clearColor())
        win.setReleasedWhenClosed_(False)
        view = RegionView.alloc().initWithFrame_(((0, 0), screen.frame().size))
        view.onDone = self.areaPicked
        win.setContentView_(view)
        self.overlay = win
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        win.makeKeyAndOrderFront_(None)
        win.makeFirstResponder_(view)

    @objc.python_method
    def areaPicked(self, rect):
        self.overlay.orderOut_(None)
        self.overlay = None
        if rect is not None:
            main_h = NSScreen.screens()[0].frame().size.height
            # Cocoa (bottom-left origin) -> screencapture -R (top-left origin)
            region = [rect.origin.x, main_h - (rect.origin.y + rect.size.height),
                      rect.size.width, rect.size.height]
            self.save(capture="region", region=region)
        self.syncCapture()

    @objc.python_method
    def updateExplainHint(self):
        self.explainRow.set_hint("Letter + a one-line reason" if self.settings["explain"]
                                 else "Answer only (fewer tokens)")

    @objc.python_method
    def explainToggled(self, on):
        self.save(explain=on)
        self.updateExplainHint()

    @objc.python_method
    def capsToggled(self, on):
        self.save(caps_blink=on)

    @objc.python_method
    def syncHotkey(self):
        parts = self.settings["hotkey_label"].split(" + ")
        self.keycaps.set_keys(parts)
        glyphs = [p[0] if p[:1] in MOD_GLYPHS else p for p in parts]
        self.captureBtn.set_hint(("" if all(g in MOD_GLYPHS for g in glyphs) else " ").join(glyphs))

    def recordHotkey_(self, sender):
        self.recording, self.recorded = True, {}
        self.pressed.clear()
        self.keycaps.set_message("Press keys…  (Esc cancels)", ACCENT)
        self.recordBtn.set_active(False)

    @objc.python_method
    def finishRecording(self, ids=None, text=None, error=None):
        self.recording = False
        self.recordBtn.set_active(True)
        if ids:
            self.save(hotkey=ids, hotkey_label=text)
        if error:
            self.keycaps.set_message(error, WARN)
            AppHelper.callLater(1.5, self.finishRecording)
        else:
            self.syncHotkey()
        if self.tile.mode == "idle":
            self.showIdle()

    def openPrivacy_(self, sender):
        import Quartz
        from ApplicationServices import AXIsProcessTrusted
        pane = "Privacy_Accessibility" if not AXIsProcessTrusted() else "Privacy_ScreenCapture"
        if not Quartz.CGPreflightScreenCaptureAccess():
            Quartz.CGRequestScreenCaptureAccess()
        NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(
            f"x-apple.systempreferences:com.apple.preference.security?{pane}"))

    def captureNow_(self, sender):
        self.hidePanel()
        self.trigger(delay=0.35)  # let the panel fade so the real window is in front

    def quitApp_(self, sender):
        NSApplication.sharedApplication().terminate_(None)

    # -- hotkey (pynput thread) -------------------------------------------------
    @objc.python_method
    def onPress(self, key):
        kid = key_id(key)
        if self.recording:
            if key == keyboard.Key.esc:
                AppHelper.callAfter(self.finishRecording)
            else:
                self.recorded[kid] = key_label(key)
            return
        self.pressed.add(kid)
        if self.settings["trigger"] == "hotkey" and set(self.settings["hotkey"]) <= self.pressed:
            self.pressed.clear()
            AppHelper.callAfter(self.hidePanel)
            self.trigger()

    @objc.python_method
    def onRelease(self, key):
        self.pressed.discard(key_id(key))
        if self.recording and self.recorded:
            rec, self.recorded = self.recorded, {}
            if len(rec) >= 2:
                ids = sorted(rec, key=lambda k: (MOD_ORDER.index(k) if k in MOD_ORDER else 9, k))
                AppHelper.callAfter(self.finishRecording, ids, " + ".join(rec[k] for k in ids))
            else:
                AppHelper.callAfter(self.finishRecording, None, None, "Need 2+ keys at once")

    # -- hot corners (main thread timer) -------------------------------------------
    def pollCorner_(self, timer):
        mode = self.settings["trigger"]
        if mode == "hotkey" or self.recording:
            return
        p = NSEvent.mouseLocation()  # global, bottom-left origin, same space as screen frames
        hit, near = False, False
        for scr in NSScreen.screens():
            f = scr.frame()
            x0, y0 = f.origin.x, f.origin.y
            x1 = x0 + f.size.width
            corners = ([(x0, y0)] if mode in ("left", "both") else []) + \
                      ([(x1, y0)] if mode in ("right", "both") else [])
            for cx, cy in corners:
                dx, dy = abs(p.x - cx), abs(p.y - cy)
                if dx <= CORNER_EDGE and dy <= CORNER_EDGE:
                    hit = True
                if dx < CORNER_REARM and dy < CORNER_REARM:
                    near = True
        if not near:
            self.cornerArmed = True
        if not hit or not self.cornerArmed:
            self.cornerSince = None
            return
        now = time.time()
        if self.cornerSince is None:
            self.cornerSince = now
        elif now - self.cornerSince >= CORNER_DWELL:
            self.cornerSince, self.cornerArmed = None, False
            self.hidePanel()
            self.trigger()

    # -- pipeline -----------------------------------------------------------------
    @objc.python_method
    def trigger(self, delay=0.0):
        if self.recording or not self.busy.acquire(blocking=False):
            return
        threading.Thread(target=self.run, args=(delay,), daemon=True).start()

    @objc.python_method
    def run(self, delay):
        ui = AppHelper.callAfter
        s = dict(self.settings)
        try:
            time.sleep(delay)
            ui(self.showBusy, "Select the question…" if s["capture"] == "select" else "Capturing…")
            t0 = time.time()
            shot = capture_screen(self.workdir, s["capture"], s["region"])
            ui(self.showBusy, "Reading…")
            content, sent = build_content(shot, s["send_mode"], s["question"])
            os.remove(shot)
            ui(self.showBusy, f"Asking Claude ({sent})…")
            letter, why, tok_in, tok_out, kind = ask_claude(content, s["model"], s["effort"],
                                                            s["explain"], s["question"])
            why = why or "Answer-only mode – turn on Explain for a reason."
            secs = time.time() - t0
            model = next(k for k, v in MODELS.items() if v == s["model"])
            meta = (f"{secs:.1f}s · {tok_in:,} in / {tok_out:,} out tok\n"
                    f"{sent} · {model} · {s['effort']}" + ("" if s["explain"] else " · answer only")
                    + (f" · auto → {'define' if kind == 'define' else 'answer'}"
                       if s["question"] == "auto"
                       else f" · {QUESTION_TAGS[s['question']]}" if s["question"] in QUESTION_TAGS
                       else ""))
            entry = {"letter": letter, "in": tok_in, "out": tok_out, "secs": secs,
                     "sent": sent, "when": time.strftime("%H:%M")}
            ui(self.showAnswer, letter, why, meta, entry, kind)
            if s["caps_blink"]:
                CAPS.blink_letter(letter)
        except CaptureCancelled:
            ui(self.showIdle)
        except Exception as e:  # noqa: BLE001 - surface anything in the panel
            ui(self.showError, f"{type(e).__name__}: {e}"[:300])
        finally:
            self.busy.release()


if __name__ == "__main__":
    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)  # menu bar only
    controller = Controller.alloc().init()
    warm_mathtext()
    AppHelper.runEventLoop()
