"""UI text in every language. t("key", **values) returns the current language's string.
To add a language: add its code to LANGUAGES and a block to STRINGS (missing keys fall
back to English)."""

LANGUAGES = {"en": "English", "hu": "Magyar"}
_lang = "en"

STRINGS = {
    "en": {
        # header / status
        "ready": "Ready", "done": "Done", "error": "Error",
        "capturing": "Capturing…", "select_question": "Select the question…",
        "reading": "Reading…", "asking": "Asking {ai} ({sent})…",
        # main view
        "capture_now": "Capture now", "quit": "Quit", "open_settings": "Open Settings",
        "needs": "⚠︎ Needs {what}",
        "perm_accessibility": "Accessibility (hotkey)", "perm_screen": "Screen Recording",
        "recent": "RECENT", "settings": "SETTINGS",
        "sends": "{n} send · {tok} tok", "sends_n": "{n} sends · {tok} tok",
        "idle_hint": "{trigger} to capture the front window.",
        "hold": "Hold {keys}",
        "corner_left": "Move the mouse into the bottom-left corner",
        "corner_right": "Move the mouse into the bottom-right corner",
        "corner_both": "Move the mouse into a bottom corner",
        "no_reason": "Answer only. Turn on Explain to get a reason.",
        "sent_text": "text", "sent_image": "image",
        "answer_only": "answer only", "auto_define": "auto → define", "auto_answer": "auto → answer",
        "tag_any": "any Q", "tag_define": "define",
        # settings
        "questions": "QUESTIONS", "model": "MODEL", "effort": "EFFORT", "capture": "CAPTURE",
        "saved_area": "CAPTURE   ·   SAVED AREA {w}×{h}", "send_as": "SEND AS",
        "activate_with": "ACTIVATE WITH", "hotkey": "HOTKEY",
        "q_chips": ["Auto", "Choice", "Any", "Define"],
        "default_model": "Default",
        "effort_chips": ["Low", "Med", "High", "XHigh", "Max"],
        "capture_chips": ["Window", "Select", "Area"],
        "send_chips": ["Auto", "Text", "Image"],
        "trigger_chips": ["Hotkey", "↙ Corner", "↘ Corner", "Both ↙↘"],
        "set_area": "Set area…", "record": "Record…",
        "explain": "Explain", "explain_on": "Letter + a one-line reason",
        "explain_off": "Answer only (fewer tokens)",
        "caps_blink": "Caps Lock blink", "caps_hint": "The light blinks the answer: A=1, B=2, C=3…",
        "press_keys": "Press keys…  (Esc cancels)", "need_2_keys": "Need 2+ keys at once",
        # tabs / about / updates / menu
        "tabs": ["Answer", "History", "Settings"],
        "sub_tabs": ["AI", "Capture", "App"],
        "ai": "AI", "account": "ACCOUNT", "checking_account": "Checking…",
        "signed_in": "Signed in", "signed_out": "Not signed in",
        "not_installed": "{ai} CLI isn't installed", "sign_in": "Sign in…", "install": "Install…",
        "cli_missing": "{ai} CLI not found. Install it, then sign in under Settings → AI.",
        "no_sends": "No sends yet. Capture something and it shows up here.",
        "about": "ABOUT", "version_line": "Version {v}",
        "check_updates": "Check for updates", "checking": "Checking for updates…",
        "up_to_date": "You're up to date.", "update_available": "Update available: {v}",
        "update_now": "Update", "update_to": "Update to {v}", "downloading": "Downloading {v}…",
        "check_failed": "Couldn't check: {e}", "update_failed": "Couldn't update: {e}",
        "open_releases": "Open the Releases page",
        "icon": "ICON", "icon_chips": ["Letter", "Signal bars", "Dots"],
        "all_recent": "All →",
        "made_by": "Made by DJRehab", "github_profile": "GitHub: DJRehab",
        "releases_page": "Releases page", "open_panel": "Open panel",
        "update_notify": "Version {v} is available. Right-click the icon → Update.",
        # preferences (gear)
        "preferences": "PREFERENCES", "language": "LANGUAGE",
        # overlay / tray / notifications
        "overlay_hint": "Drag a box around where the question + answers appear  ·  Esc to cancel",
        "tray_idle": "Taskbar Assistant\n{hint} to capture.",
        "updated": "Updated from v{old} to v{new}.",
        "installed": "v{new} is installed. Find it here in the tray, or in the Start menu.",
    },
    "hu": {
        "ready": "Kész", "done": "Kész", "error": "Hiba",
        "capturing": "Fotózás…", "select_question": "Jelöld ki a kérdést…",
        "reading": "Olvasás…", "asking": "{ai} gondolkodik ({sent})…",
        "capture_now": "Fotózás most", "quit": "Kilépés", "open_settings": "Beállítások",
        "needs": "⚠︎ Engedély kell: {what}",
        "perm_accessibility": "Kisegítő lehetőségek (gyorsbillentyű)",
        "perm_screen": "Képernyőfelvétel",
        "recent": "LEGUTÓBBI", "settings": "BEÁLLÍTÁSOK",
        "sends": "{n} küldés · {tok} token", "sends_n": "{n} küldés · {tok} token",
        "idle_hint": "{trigger} az előtérben lévő ablak fotózásához.",
        "hold": "Tartsd lenyomva: {keys}",
        "corner_left": "Vidd az egeret a bal alsó sarokba",
        "corner_right": "Vidd az egeret a jobb alsó sarokba",
        "corner_both": "Vidd az egeret valamelyik alsó sarokba",
        "no_reason": "Csak válasz. Az indokláshoz kapcsold be a Magyarázatot.",
        "sent_text": "szöveg", "sent_image": "kép",
        "answer_only": "csak válasz", "auto_define": "auto → magyaráz",
        "auto_answer": "auto → válaszol",
        "tag_any": "bármi", "tag_define": "magyaráz",
        "questions": "KÉRDÉSEK", "model": "MODELL", "effort": "ERŐFESZÍTÉS", "capture": "FOTÓZÁS",
        "saved_area": "FOTÓZÁS   ·   MENTETT TERÜLET {w}×{h}", "send_as": "KÜLDÉS MINT",
        "activate_with": "INDÍTÁS", "hotkey": "GYORSBILLENTYŰ",
        "q_chips": ["Auto", "Választós", "Bármi", "Magyaráz"],
        "default_model": "Alap",
        "effort_chips": ["Kevés", "Közepes", "Sok", "Extra", "Max"],
        "capture_chips": ["Ablak", "Kijelölés", "Terület"],
        "send_chips": ["Auto", "Szöveg", "Kép"],
        "trigger_chips": ["Billentyű", "↙ Sarok", "↘ Sarok", "Mindkettő"],
        "set_area": "Terület…", "record": "Felvétel…",
        "explain": "Magyarázat", "explain_on": "Betű + egysoros indoklás",
        "explain_off": "Csak a válasz (kevesebb token)",
        "caps_blink": "Caps Lock villogás",
        "caps_hint": "A lámpa kivillogja a választ: A=1, B=2, C=3…",
        "press_keys": "Nyomd le a billentyűket…  (Esc: mégse)",
        "need_2_keys": "Egyszerre legalább 2 billentyű kell",
        "tabs": ["Válasz", "Előzmények", "Beállítások"],
        "sub_tabs": ["MI", "Fotózás", "Alkalmazás"],
        "ai": "MI", "account": "FIÓK", "checking_account": "Ellenőrzés…",
        "signed_in": "Bejelentkezve", "signed_out": "Nincs bejelentkezve",
        "not_installed": "A(z) {ai} CLI nincs telepítve", "sign_in": "Belépés…",
        "install": "Telepítés…",
        "cli_missing": "A(z) {ai} CLI nem található. Telepítsd, majd lépj be: Beállítások → MI.",
        "no_sends": "Még nincs küldés. Fotózz valamit, és itt megjelenik.",
        "about": "NÉVJEGY", "version_line": "Verzió: {v}",
        "check_updates": "Frissítés keresése", "checking": "Frissítés keresése…",
        "up_to_date": "A legfrissebb verziót használod.",
        "update_available": "Frissítés érhető el: {v}",
        "update_now": "Frissítés", "update_to": "Frissítés erre: {v}",
        "downloading": "{v} letöltése…",
        "check_failed": "Nem sikerült ellenőrizni: {e}", "update_failed": "Nem sikerült frissíteni: {e}",
        "open_releases": "Releases oldal megnyitása",
        "icon": "IKON", "icon_chips": ["Betű", "Jelzősáv", "Pöttyök"],
        "all_recent": "Mind →",
        "made_by": "Készítette: DJRehab", "github_profile": "GitHub: DJRehab",
        "releases_page": "Releases oldal", "open_panel": "Panel megnyitása",
        "update_notify": "Elérhető a(z) {v} verzió. Jobb klikk az ikonra → Frissítés.",
        "preferences": "TOVÁBBI BEÁLLÍTÁSOK", "language": "NYELV",
        "overlay_hint": "Húzz egy keretet a kérdés és a válaszok köré  ·  Esc: mégse",
        "tray_idle": "Taskbar Assistant\n{hint} a fotózáshoz.",
        "updated": "Frissítve: v{old} → v{new}.",
        "installed": "A v{new} telepítve. Itt találod a tálcán, vagy a Start menüben.",
    },
}


def detect() -> str:
    """The OS language if we have it, else English."""
    try:
        from PySide6.QtCore import QLocale
        code = QLocale.system().name().split("_")[0]
    except Exception:  # noqa: BLE001
        code = "en"
    return code if code in STRINGS else "en"


def set_lang(code):
    global _lang
    _lang = code if code in STRINGS else "en"


def lang() -> str:
    return _lang


def t(key, **kw):
    s = STRINGS[_lang].get(key, STRINGS["en"][key])
    return s.format(**kw) if kw and isinstance(s, str) else s
