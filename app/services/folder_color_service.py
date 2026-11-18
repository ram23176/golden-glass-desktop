"""Folder Color Manager-এর মূল লজিক।

রং প্রয়োগ:
  1. ফোল্ডারের আগের অবস্থা (আগের আইকন, attribute) ডেটাবেসে লেখা — Restore-এর জন্য
  2. ফোল্ডারের ভেতরে লুকানো "GoldenGlass-<রং>-<hash>.ico" ফাইল রাখা
     (প্রতি রঙে আলাদা নাম, তাই Windows-এর পুরনো আইকন cache বাধা দেয় না)
  3. desktop.ini-তে আপেক্ষিক পাথ দিয়ে আইকন সেট — ফোল্ডার সরালেও রং থাকে
Restore:
  আগের আইকন (থাকলে) ফেরানো, আমাদের .ico মোছা, আগের attribute ফেরানো।
"""

import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.database.connection import Database
from app.services import windows_folder as wf

log = logging.getLogger(__name__)

ICON_PREFIX = "GoldenGlass-"
HISTORY_LIMIT = 300


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize(folder: str | Path) -> str:
    return str(Path(folder).resolve())


class FolderColorService:
    def __init__(self, db: Database):
        self.db = db

    # ---------------- পড়া ----------------
    def get(self, folder: str | Path) -> dict | None:
        row = self.db.fetchone("SELECT * FROM folder_customizations WHERE folder_path = ?", (normalize(folder),))
        return dict(row) if row else None

    def list_customized(self) -> list[dict]:
        rows = self.db.fetchall("SELECT * FROM folder_customizations ORDER BY applied_at DESC")
        result = []
        for r in rows:
            d = dict(r)
            d["exists"] = Path(d["folder_path"]).is_dir()
            result.append(d)
        return result

    def history(self, limit: int = 30) -> list[dict]:
        rows = self.db.fetchall("SELECT * FROM folder_color_history ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in rows]

    def _record(self, folder: str, action: str, key: str | None, hex_color: str | None) -> None:
        self.db.execute(
            "INSERT INTO folder_color_history (folder_path, action, color_key, color_hex, at) VALUES (?, ?, ?, ?, ?)",
            (folder, action, key, hex_color, _now()),
        )
        self.db.execute(
            """DELETE FROM folder_color_history WHERE id NOT IN
               (SELECT id FROM folder_color_history ORDER BY id DESC LIMIT ?)""",
            (HISTORY_LIMIT,),
        )

    # ---------------- প্রিয় রং ----------------
    def favorites(self) -> list[str]:
        return [r["color_hex"] for r in self.db.fetchall(
            "SELECT color_hex FROM folder_favorite_colors ORDER BY id")]

    def add_favorite(self, hex_color: str) -> None:
        self.db.execute(
            "INSERT OR IGNORE INTO folder_favorite_colors (color_hex, added_at) VALUES (?, ?)",
            (hex_color.upper(), _now()),
        )

    def remove_favorite(self, hex_color: str) -> None:
        self.db.execute("DELETE FROM folder_favorite_colors WHERE color_hex = ?", (hex_color.upper(),))

    # ---------------- রং প্রয়োগ ----------------
    def apply(self, folder: str | Path, color_key: str, ico_bytes: bytes,
              color_hex: str | None = None) -> str | None:
        """সফল হলে None, নইলে Error-এর i18n key।"""
        reason = wf.blocked_reason(Path(folder))
        if reason:
            return reason
        folder = Path(normalize(folder))
        path = str(folder)

        existing = self.get(path)
        if existing:
            original_icon = existing["original_icon"]
            original_index = existing["original_icon_index"]
            original_attrs = existing["original_attributes"]
        else:
            original_icon, original_index = wf.read_folder_icon(folder)
            if original_icon and Path(original_icon).name.startswith(ICON_PREFIX):
                original_icon, original_index = None, 0   # আগের কোনো সেশনের অবশিষ্ট আমাদের আইকন
            original_attrs = wf.get_attributes(folder)

        safe_key = "".join(ch for ch in color_key if ch.isalnum()) or "custom"
        name = f"{ICON_PREFIX}{safe_key}-{hashlib.sha1(ico_bytes).hexdigest()[:8]}.ico"
        icon_path = folder / name
        try:
            wf.delete_file(icon_path)
            icon_path.write_bytes(ico_bytes)
            wf.hide_file(icon_path)
        except OSError as exc:
            log.warning("আইকন ফাইল লেখা যায়নি %s: %s", folder, exc)
            return "fc_err_permission"

        try:
            wf.write_folder_icon(folder, name, 0)
        except OSError as exc:
            log.warning("desktop.ini লেখা যায়নি %s: %s", folder, exc)
            try:
                wf.delete_file(icon_path)
            except OSError:
                pass
            return "fc_err_failed"

        self._delete_our_icons(folder, keep=name)
        wf.notify_shell(folder)

        self.db.execute(
            """
            INSERT INTO folder_customizations (folder_path, color_key, color_hex, icon_file, original_icon,
                                               original_icon_index, original_attributes, applied_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(folder_path) DO UPDATE SET color_key = excluded.color_key,
                color_hex = excluded.color_hex, icon_file = excluded.icon_file,
                applied_at = excluded.applied_at
            """,
            (path, color_key, color_hex, name, original_icon, original_index, original_attrs, _now()),
        )
        self._record(path, "apply", color_key, color_hex)
        log.info("ফোল্ডারের রং (%s): %s", color_key, path)
        return None

    # ---------------- Restore ----------------
    def restore(self, folder: str | Path) -> str | None:
        path = normalize(folder)
        row = self.get(path)
        folder = Path(path)

        if row is None:
            # ডেটাবেসে নেই, কিন্তু ফোল্ডারে আমাদের আইকন থাকতে পারে (যেমন ডেটা মুছে ফেলা হয়েছিল)
            current, _ = wf.read_folder_icon(folder) if folder.is_dir() else (None, 0)
            if not current or not Path(current).name.startswith(ICON_PREFIX):
                return "fc_err_not_customized"
            row = {"original_icon": None, "original_icon_index": 0, "original_attributes": 0}

        if folder.is_dir():
            try:
                wf.write_folder_icon(folder, row["original_icon"], row["original_icon_index"])
            except OSError as exc:
                log.warning("Restore ব্যর্থ %s: %s", folder, exc)
                return "fc_err_failed"
            self._delete_our_icons(folder)
            if not row["original_icon"]:
                wf.restore_folder_attributes(folder, row["original_attributes"])
            wf.notify_shell(folder)

        # ফোল্ডার না থাকলে শুধু রেকর্ড মুছে ফেলা হয়
        self.db.execute("DELETE FROM folder_customizations WHERE folder_path = ?", (path,))
        self._record(path, "restore", None, None)
        log.info("ফোল্ডারের আসল আইকন ফেরানো হয়েছে: %s", path)
        return None

    def restore_all(self) -> tuple[int, int]:
        ok = failed = 0
        for row in self.list_customized():
            if self.restore(row["folder_path"]) is None:
                ok += 1
            else:
                failed += 1
        return ok, failed

    @staticmethod
    def _delete_our_icons(folder: Path, keep: str | None = None) -> None:
        for f in folder.glob(f"{ICON_PREFIX}*.ico"):
            if f.name != keep:
                try:
                    wf.delete_file(f)
                except OSError as exc:
                    log.warning("পুরনো আইকন মোছা যায়নি %s: %s", f, exc)
