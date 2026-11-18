"""থিম — অ্যাপের নিজস্ব UI-এর রং (Windows-এর Taskbar/Start Menu/Explorer নয়)।

একটি থিম = নাম + মূল মোড (dark/light) + ৮টি রং:
    background, glass (কার্ড), accent, accent2 (গ্রেডিয়েন্ট সঙ্গী), border, glow, button, text
অন্য মোডের (ডার্ক↔লাইট) রং accent থেকে স্বয়ংক্রিয়ভাবে তৈরি হয়, তাই যেকোনো থিম
হেডারের 🌙/☀️ বাটনে দুই মোডেই কাজ করে।

resolve() থিম + মোড + Appearance (স্বচ্ছতা ইত্যাদি) মিলিয়ে QML-এর জন্য সম্পূর্ণ রঙের তালিকা দেয়।
"""

import json
import logging
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtGui import QColor

from app.database.connection import Database

log = logging.getLogger(__name__)

ROLES = ("background", "glass", "accent", "accent2", "border", "glow", "button", "text")
EXPORT_FORMAT = "golden-glass-theme"
MAX_IMPORT_BYTES = 64 * 1024

DEFAULT_APPEARANCE = {
    "cardOpacity": 0.60,
    "radius": 16,
    "glow": 1.0,
    "animSpeed": 1.0,
    "blur": 48,
    "wallpaperBackground": True,
}
APPEARANCE_LIMITS = {
    "cardOpacity": (0.30, 0.95),
    "radius": (6, 28),
    "glow": (0.0, 1.5),
    "animSpeed": (0.5, 2.0),
    "blur": (0, 64),
}

# force_mode: থিমটি প্রয়োগ করলে অ্যাপের মোডও সেই অনুযায়ী বদলাবে (Dark Glass / Light Glass)
BUILTIN_THEMES: list[dict] = [
    {
        "id": "golden_glass", "mode": "dark",
        "colors": {"background": "#14101F", "glass": "#261C30", "accent": "#FFB800", "accent2": "#FF8C00",
                   "border": "#FFBF4D", "glow": "#FFB800", "button": "#FFC21A", "text": "#FFF7E8"},
        "variant": {"light": {"background": "#F4ECE2", "glass": "#FFFFFF", "text": "#2A1E12", "border": "#D98C0D"}},
    },
    {
        "id": "royal_purple", "mode": "dark",
        "colors": {"background": "#120B24", "glass": "#24173F", "accent": "#A855F7", "accent2": "#6D28D9",
                   "border": "#C4A1FF", "glow": "#9B5CFF", "button": "#B57BFF", "text": "#F6F0FF"},
    },
    {
        "id": "ocean_blue", "mode": "dark",
        "colors": {"background": "#07131F", "glass": "#0F2537", "accent": "#38BDF8", "accent2": "#2563EB",
                   "border": "#7DD3FC", "glow": "#38BDF8", "button": "#4CC6FA", "text": "#EEF8FF"},
    },
    {
        "id": "emerald_green", "mode": "dark",
        "colors": {"background": "#071A14", "glass": "#0F2B22", "accent": "#34D399", "accent2": "#059669",
                   "border": "#6EE7B7", "glow": "#10B981", "button": "#3EDBA3", "text": "#ECFDF5"},
    },
    {
        "id": "rose_pink", "mode": "dark",
        "colors": {"background": "#1F0B16", "glass": "#34142A", "accent": "#FF4FA3", "accent2": "#E11D74",
                   "border": "#FF9CCB", "glow": "#FF4FA3", "button": "#FF6BB3", "text": "#FFF0F7"},
    },
    {
        "id": "dark_glass", "mode": "dark", "force_mode": True,
        "colors": {"background": "#0E0F13", "glass": "#1E2028", "accent": "#CBD5E1", "accent2": "#64748B",
                   "border": "#94A3B8", "glow": "#E2E8F0", "button": "#E2E8F0", "text": "#F1F5F9"},
    },
    {
        "id": "light_glass", "mode": "light", "force_mode": True,
        "colors": {"background": "#EEF3FA", "glass": "#FFFFFF", "accent": "#3B82F6", "accent2": "#06B6D4",
                   "border": "#3B82F6", "glow": "#60A5FA", "button": "#3B82F6", "text": "#1E293B"},
    },
]
BUILTIN_IDS = {t["id"] for t in BUILTIN_THEMES}
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------- রঙের হিসাব ----------------

def _c(hex_color: str) -> QColor:
    return QColor(hex_color)


def mix(a: str, b: str, t: float) -> str:
    ca, cb = _c(a), _c(b)
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * t),
        round(ca.green() + (cb.green() - ca.green()) * t),
        round(ca.blue() + (cb.blue() - ca.blue()) * t),
    ).name().upper()


def argb(hex_color: str, alpha: float) -> str:
    """'#AARRGGBB' — QML সরাসরি বোঝে।"""
    c = _c(hex_color)
    return "#{:02X}{:02X}{:02X}{:02X}".format(round(max(0.0, min(1.0, alpha)) * 255), c.red(), c.green(), c.blue())


def luminance(hex_color: str) -> float:
    c = _c(hex_color)
    return (0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()) / 255


def derive_variant(colors: dict, to_dark: bool) -> dict:
    """একটি মোডের রং থেকে অন্য মোডের রং (accent অক্ষত রেখে)।"""
    c = dict(colors)
    accent = c["accent"]
    if to_dark:
        c.update(background=mix(accent, "#000000", 0.90), glass=mix(accent, "#000000", 0.80),
                 text=mix(accent, "#FFFFFF", 0.93), border=mix(accent, "#FFFFFF", 0.30))
    else:
        c.update(background=mix(accent, "#FFFFFF", 0.90), glass="#FFFFFF",
                 text=mix(accent, "#000000", 0.86), border=mix(accent, "#000000", 0.15))
    return c


def clamp_appearance(values: dict | None) -> dict:
    result = dict(DEFAULT_APPEARANCE)
    for key, default in DEFAULT_APPEARANCE.items():
        if values is None or key not in values:
            continue
        v = values[key]
        if key == "wallpaperBackground":
            result[key] = bool(v)
            continue
        try:
            lo, hi = APPEARANCE_LIMITS[key]
            result[key] = max(lo, min(hi, float(v)))
        except (TypeError, ValueError):
            pass
    result["radius"] = int(round(result["radius"]))
    result["blur"] = int(round(result["blur"]))
    return result


def resolve(theme: dict, dark: bool, look: dict) -> dict:
    """থিম + মোড + Appearance → QML-এর সব রং (hex বা #AARRGGBB)।"""
    native_dark = theme["mode"] == "dark"
    colors = dict(theme["colors"])
    if dark != native_dark:
        colors = derive_variant(colors, dark)
        colors.update(theme.get("variant", {}).get("dark" if dark else "light", {}))

    bg, glass, text = colors["background"], colors["glass"], colors["text"]
    accent, accent2, border = colors["accent"], colors["accent2"], colors["border"]
    op = look["cardOpacity"]
    white, black = "#FFFFFF", "#000000"

    p = {
        "dark": dark,
        "background": bg,
        "accent": accent,
        "accent2": accent2,
        "accentLight": mix(accent, white, 0.35),
        "accentSoft": argb(accent, 0.16),
        "accentEdge": argb(mix(accent, white, 0.55), 0.90),
        "glow": colors["glow"],
        "buttonTop": colors["button"],
        "buttonBottom": accent2,
        "onAccent": mix(colors["button"], black, 0.86) if luminance(colors["button"]) > 0.55 else "#FFFFFF",
        "text": text,
    }
    if dark:
        p.update(
            overlayTop=argb(bg, 0.55), overlayBottom=argb(bg, 0.85),
            glass=argb(glass, op), glassHover=argb(mix(glass, white, 0.06), min(1.0, op + 0.12)),
            glassStrong=argb(glass, min(1.0, op + 0.22)), glassInput=argb(black, 0.28),
            popupFill=argb(mix(glass, black, 0.25), 0.96),
            sheen=argb(white, 0.07), divider=argb(white, 0.08), track=argb(white, 0.10),
            border=argb(border, 0.30), borderHover=argb(border, 0.75),
            textMuted=mix(text, bg, 0.30), accentText=mix(accent, white, 0.15),
            bgGradA=mix(bg, accent2, 0.20), bgGradB=mix(bg, accent, 0.14), bgGradC=mix(bg, accent2, 0.32),
        )
    else:
        p.update(
            overlayTop=argb(bg, 0.70), overlayBottom=argb(bg, 0.88),
            glass=argb(glass, max(0.25, op - 0.05)), glassHover=argb(glass, min(1.0, op + 0.15)),
            glassStrong=argb(glass, min(1.0, op + 0.20)), glassInput=argb(white, 0.70),
            popupFill=argb(mix(bg, white, 0.6), 0.97),
            sheen=argb(white, 0.45), divider=argb(black, 0.08), track=argb(black, 0.09),
            border=argb(border, 0.40), borderHover=argb(border, 0.80),
            textMuted=mix(text, bg, 0.40), accentText=mix(accent, black, 0.35),
            bgGradA=mix(bg, accent, 0.18), bgGradB=mix(bg, accent2, 0.12), bgGradC=mix(bg, accent, 0.30),
        )
    return p


# ---------------- সংরক্ষণ ----------------

class ThemeService:
    def __init__(self, db: Database):
        self.db = db

    def custom_themes(self) -> list[dict]:
        result = []
        for row in self.db.fetchall("SELECT * FROM themes ORDER BY created_at"):
            colors = {r["role"]: r["hex"] for r in self.db.fetchall(
                "SELECT role, hex FROM custom_theme_colors WHERE theme_id = ?", (row["id"],))}
            base = dict(BUILTIN_THEMES[0]["colors"])          # কোনো role না থাকলে Golden-এর রং
            base.update({k: v for k, v in colors.items() if k in ROLES})
            result.append({"id": row["id"], "name": row["name"], "mode": row["mode"],
                           "colors": base, "builtin": False})
        return result

    def all_themes(self) -> list[dict]:
        builtins = [dict(t, builtin=True, name="") for t in BUILTIN_THEMES]
        return builtins + self.custom_themes()

    def get(self, theme_id: str) -> dict | None:
        return next((t for t in self.all_themes() if t["id"] == theme_id), None)

    def save_custom(self, theme_id: str | None, name: str, mode: str, colors: dict) -> str:
        theme_id = theme_id or f"custom_{uuid.uuid4().hex[:10]}"
        name = (name or "").strip()[:40] or "Custom"
        mode = mode if mode in ("dark", "light") else "dark"
        now = _now()
        self.db.execute(
            """INSERT INTO themes (id, name, mode, created_at, updated_at) VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET name = excluded.name, mode = excluded.mode,
                                             updated_at = excluded.updated_at""",
            (theme_id, name, mode, now, now),
        )
        for role in ROLES:
            hex_color = colors.get(role)
            if hex_color and HEX_RE.match(hex_color):
                self.db.execute(
                    """INSERT INTO custom_theme_colors (theme_id, role, hex) VALUES (?, ?, ?)
                       ON CONFLICT(theme_id, role) DO UPDATE SET hex = excluded.hex""",
                    (theme_id, role, hex_color.upper()),
                )
        return theme_id

    def delete_custom(self, theme_id: str) -> bool:
        if theme_id in BUILTIN_IDS:
            return False
        self.db.execute("DELETE FROM themes WHERE id = ?", (theme_id,))
        return True

    def unique_name(self, name: str, display_names: list[str]) -> str:
        if name not in display_names:
            return name
        i = 2
        while f"{name} ({i})" in display_names:
            i += 1
        return f"{name} ({i})"

    # ---------------- Import / Export ----------------

    @staticmethod
    def export_json(theme: dict, display_name: str) -> str:
        data = {
            "format": EXPORT_FORMAT,
            "version": 1,
            "name": display_name,
            "mode": theme["mode"],
            "colors": {role: theme["colors"][role].upper() for role in ROLES},
            "exported_at": _now(),
            "app": "Golden Glass Desktop",
        }
        return json.dumps(data, ensure_ascii=False, indent=2)

    @staticmethod
    def parse_import(path: Path) -> dict:
        """ফাইল যাচাই করে {name, mode, colors} ফেরত দেয়; সমস্যা হলে ValueError(i18n key)।"""
        path = Path(path)
        if not path.is_file() or path.stat().st_size > MAX_IMPORT_BYTES:
            raise ValueError("th_err_file")
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("th_err_file") from None
        if not isinstance(data, dict) or data.get("format") != EXPORT_FORMAT:
            raise ValueError("th_err_format")
        colors_in = data.get("colors")
        if not isinstance(colors_in, dict):
            raise ValueError("th_err_format")
        colors = {}
        for role in ROLES:
            value = colors_in.get(role)
            if isinstance(value, str) and HEX_RE.match(value.strip()):
                colors[role] = value.strip().upper()
        if "accent" not in colors:
            raise ValueError("th_err_format")
        base = dict(BUILTIN_THEMES[0]["colors"])
        base.update(colors)
        name = data.get("name") if isinstance(data.get("name"), str) else ""
        name = re.sub(r"[\x00-\x1f]", "", name).strip()[:40] or "Imported"
        mode = data.get("mode") if data.get("mode") in ("dark", "light") else "dark"
        return {"name": name, "mode": mode, "colors": base}
