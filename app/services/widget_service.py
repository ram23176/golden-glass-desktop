"""ডেস্কটপ উইজেটের সেটিংস ও শর্টকাট।

- widget_settings: প্রতিটি উইজেটের অবস্থা (ডেটাবেসে স্থায়ী)
- widget_shortcuts: শর্টকাট উইজেটের সফটওয়্যার/ফোল্ডার
- detect_presets(): এই কম্পিউটারে আসলে আছে এমন জনপ্রিয় সফটওয়্যার (VS Code, Chrome …)
- launch(): ব্যবহারকারীর বেছে নেওয়া প্রোগ্রাম/ফোল্ডার খোলা (Windows ShellExecute — কোনো কমান্ড লাইন তৈরি হয় না)
"""

import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.database.connection import Database

log = logging.getLogger(__name__)

WIDGET_IDS = ("clock", "system", "shortcuts")
MAX_SHORTCUTS = 12

# উইজেটের ডিফল্ট আকার ও নিজস্ব অপশন
DEFAULTS = {
    "clock": {"size": (320, 160), "min": (200, 100),
              "options": {"hour24": False, "showSeconds": False, "showDate": True}},
    "system": {"size": (300, 250), "min": (220, 160),
               "options": {"cpu": True, "ram": True, "disk": True, "battery": True, "network": True}},
    "shortcuts": {"size": (320, 210), "min": (180, 110), "options": {}},
}
OPACITY_RANGE = (0.20, 1.0)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------- জনপ্রিয় সফটওয়্যার খোঁজা ----------------

def _env(name: str) -> str:
    return os.environ.get(name, "")


def _preset_candidates() -> list[tuple[str, list[str]]]:
    sys_root = _env("SystemRoot") or r"C:\Windows"
    sys32 = os.path.join(sys_root, "System32")
    pf, pf86, local = _env("ProgramFiles"), _env("ProgramFiles(x86)"), _env("LOCALAPPDATA")
    return [
        ("explorer", [os.path.join(sys_root, "explorer.exe")]),
        ("vscode", [os.path.join(local, "Programs", "Microsoft VS Code", "Code.exe"),
                    os.path.join(pf, "Microsoft VS Code", "Code.exe")]),
        ("chrome", [os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
                    os.path.join(local, "Google", "Chrome", "Application", "chrome.exe")]),
        ("edge", [os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
                  os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe")]),
        ("terminal", [os.path.join(local, "Microsoft", "WindowsApps", "wt.exe"),
                      os.path.join(sys32, "WindowsPowerShell", "v1.0", "powershell.exe")]),
        ("calculator", [os.path.join(sys32, "calc.exe")]),
        ("notepad", [os.path.join(sys32, "notepad.exe")]),
        ("taskmgr", [os.path.join(sys32, "Taskmgr.exe")]),
        ("settings", ["ms-settings:"]),
    ]


def detect_presets() -> list[dict]:
    """এই কম্পিউটারে পাওয়া গেলে তবেই তালিকায় আসে।"""
    found = []
    for key, paths in _preset_candidates():
        for p in paths:
            if p == "ms-settings:" or (p and os.path.exists(p)):
                found.append({"key": key, "target": p})
                break
    return found


def is_uri(target: str) -> bool:
    return target.startswith("ms-settings:")


def launch(target: str) -> str | None:
    """সফল হলে None, নইলে Error-এর i18n key।"""
    if not target:
        return "sc_err_missing"
    if not is_uri(target) and not os.path.exists(target):
        return "sc_err_missing"
    try:
        if sys.platform == "win32":
            os.startfile(target)          # Windows ShellExecute — .exe, .lnk, ফোল্ডার, ms-settings:
        else:
            return "sc_err_launch"
    except OSError as exc:
        log.warning("চালু করা যায়নি %s: %s", target, exc)
        return "sc_err_launch"
    return None


# ---------------- ডেটাবেস ----------------

class WidgetService:
    def __init__(self, db: Database):
        self.db = db

    def config(self, widget_id: str) -> dict:
        d = DEFAULTS[widget_id]
        row = self.db.fetchone("SELECT * FROM widget_settings WHERE widget_id = ?", (widget_id,))
        try:
            saved_opts = json.loads(row["options"]) if row else {}
        except (TypeError, ValueError):
            saved_opts = {}
        options = dict(d["options"])
        options.update({k: v for k, v in saved_opts.items() if k in options})
        return {
            "id": widget_id,
            "enabled": bool(row["enabled"]) if row else False,
            "x": row["x"] if row else None,
            "y": row["y"] if row else None,
            "width": (row["width"] if row and row["width"] else d["size"][0]),
            "height": (row["height"] if row and row["height"] else d["size"][1]),
            "minWidth": d["min"][0],
            "minHeight": d["min"][1],
            "opacity": row["opacity"] if row else 0.75,
            "alwaysOnTop": bool(row["always_on_top"]) if row else False,
            "locked": bool(row["locked"]) if row else False,
            "color": (row["color"] or "") if row else "",
            "options": options,
        }

    def update(self, widget_id: str, **fields) -> None:
        if widget_id not in WIDGET_IDS:
            return
        current = self.config(widget_id)
        current.update({k: v for k, v in fields.items() if k in current})
        lo, hi = OPACITY_RANGE
        self.db.execute(
            """
            INSERT INTO widget_settings (widget_id, enabled, x, y, width, height, opacity, always_on_top,
                                         locked, color, options, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(widget_id) DO UPDATE SET enabled = excluded.enabled, x = excluded.x, y = excluded.y,
                width = excluded.width, height = excluded.height, opacity = excluded.opacity,
                always_on_top = excluded.always_on_top, locked = excluded.locked, color = excluded.color,
                options = excluded.options, updated_at = excluded.updated_at
            """,
            (widget_id, int(bool(current["enabled"])), current["x"], current["y"],
             int(max(current["minWidth"], current["width"])), int(max(current["minHeight"], current["height"])),
             max(lo, min(hi, float(current["opacity"]))), int(bool(current["alwaysOnTop"])),
             int(bool(current["locked"])), current["color"] or None,
             json.dumps(current["options"]), _now()),
        )

    def set_option(self, widget_id: str, key: str, value) -> None:
        cfg = self.config(widget_id)
        if key in cfg["options"]:
            cfg["options"][key] = bool(value)
            self.update(widget_id, options=cfg["options"])

    # ---------------- শর্টকাট ----------------
    def shortcuts(self) -> list[dict]:
        return [dict(r) for r in self.db.fetchall("SELECT * FROM widget_shortcuts ORDER BY sort_order, id")]

    def add_shortcut(self, name: str, target: str, preset: str | None = None) -> int | None:
        """সংখ্যা পূর্ণ হলে বা আগেই থাকলে None।"""
        items = self.shortcuts()
        if len(items) >= MAX_SHORTCUTS:
            return None
        if any(os.path.normcase(i["target"]) == os.path.normcase(target) for i in items):
            return None
        cur = self.db.execute(
            "INSERT INTO widget_shortcuts (name, target, preset, sort_order, created_at) VALUES (?, ?, ?, ?, ?)",
            (name.strip()[:40] or Path(target).stem, target, preset, len(items), _now()),
        )
        return cur.lastrowid

    def remove_shortcut(self, shortcut_id: int) -> None:
        self.db.execute("DELETE FROM widget_shortcuts WHERE id = ?", (shortcut_id,))

    def get_shortcut(self, shortcut_id: int) -> dict | None:
        row = self.db.fetchone("SELECT * FROM widget_shortcuts WHERE id = ?", (shortcut_id,))
        return dict(row) if row else None
