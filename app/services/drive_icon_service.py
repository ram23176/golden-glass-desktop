"""File Explorer-এর আসল ড্রাইভ আইকন বদলানো (অ্যাপের Drive Monitor-এর রং থেকে আলাদা ফিচার)।

Windows-এর সমর্থিত per-user পদ্ধতি:
    HKEY_CURRENT_USER\\Software\\Classes\\Applications\\Explorer.exe\\Drives\\<অক্ষর>\\DefaultIcon
— শুধু বর্তমান ব্যবহারকারীর জন্য, Administrator লাগে না, System File বদলায় না।
আইকন ফাইল থাকে %LOCALAPPDATA%\\GoldenGlassDesktop\\drive_icons-এ (ড্রাইভের ভেতরে কিছু লেখা হয় না)।

দুই ধরন:
- color: নির্দিষ্ট রং
- auto:  ফাঁকা জায়গা অনুযায়ী রং; জায়গা কমে/বাড়লে অ্যাপ নিজেই আইকন হালনাগাদ করে
"""

import ctypes
import hashlib
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.database.connection import Database
from app.services.drive_icon_renderer import drive_ico_bytes

log = logging.getLogger(__name__)
IS_WINDOWS = sys.platform == "win32"
REG_BASE = r"Software\Classes\Applications\Explorer.exe\Drives"
ICON_PREFIX = "GoldenGlass-drive-"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _refresh_explorer() -> None:
    if IS_WINDOWS:
        # SHCNE_ASSOCCHANGED + SHCNF_FLUSH: Explorer আইকনগুলো নতুন করে আঁকে
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x1000, None, None)


class DriveIconService:
    def __init__(self, db: Database, icons_dir: Path):
        self.db = db
        self.icons_dir = Path(icons_dir)

    # ---------------- রেজিস্ট্রি ----------------
    @staticmethod
    def _key(letter: str) -> str:
        return f"{REG_BASE}\\{letter.upper()}\\DefaultIcon"

    def read_registry_icon(self, letter: str) -> str | None:
        if not IS_WINDOWS:
            return None
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._key(letter)) as k:
                return winreg.QueryValueEx(k, "")[0] or None
        except OSError:
            return None

    def _write_registry_icon(self, letter: str, value: str) -> None:
        import winreg
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self._key(letter)) as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, value)

    def _delete_registry_icon(self, letter: str) -> None:
        import winreg
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self._key(letter))
        except OSError:
            pass
        # ওপরের key-গুলো সম্পূর্ণ খালি হলে তবেই মোছা (অন্য কোনো সেটিং থাকলে, যেমন DefaultLabel, রেখে দেওয়া)
        parent_of_base = REG_BASE.rsplit("\\", 1)[0]          # ...\Applications\Explorer.exe
        for sub in (f"{REG_BASE}\\{letter.upper()}", REG_BASE, parent_of_base):
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub) as k:
                    subkeys, values, _ = winreg.QueryInfoKey(k)
                if subkeys or values:
                    break
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            except OSError:
                continue

    # ---------------- ডেটাবেস ----------------
    def get(self, letter: str) -> dict | None:
        row = self.db.fetchone("SELECT * FROM drive_icon_customizations WHERE drive_letter = ?", (letter.upper(),))
        return dict(row) if row else None

    def list_all(self) -> list[dict]:
        return [dict(r) for r in self.db.fetchall("SELECT * FROM drive_icon_customizations ORDER BY drive_letter")]

    # ---------------- প্রয়োগ ----------------
    def apply(self, letter: str, mode: str, hex_color: str, kind: str) -> str | None:
        """সফল হলে None, নইলে Error-এর i18n key।"""
        if not IS_WINDOWS:
            return "dr_err_icon"
        letter = letter.upper()
        existing = self.get(letter)
        if existing:
            original = existing["original_icon"]
        else:
            original = self.read_registry_icon(letter)
            if original and Path(original).name.startswith(ICON_PREFIX):
                original = None          # আগের কোনো সেশনের অবশিষ্ট আমাদের আইকন

        data = drive_ico_bytes(hex_color, kind)
        name = f"{ICON_PREFIX}{letter}-{hashlib.sha1(data).hexdigest()[:8]}.ico"   # নতুন নাম → পুরনো cache নয়
        path = self.icons_dir / name
        try:
            self.icons_dir.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            self._write_registry_icon(letter, str(path))
        except OSError as exc:
            log.warning("ড্রাইভ আইকন সেট করা যায়নি %s: %s", letter, exc)
            return "dr_err_icon"

        self._delete_old_files(letter, keep=name)
        self.db.execute(
            """
            INSERT INTO drive_icon_customizations (drive_letter, mode, color_hex, icon_file, original_icon, applied_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(drive_letter) DO UPDATE SET mode = excluded.mode, color_hex = excluded.color_hex,
                icon_file = excluded.icon_file, applied_at = excluded.applied_at
            """,
            (letter, mode, hex_color, name, original, _now()),
        )
        _refresh_explorer()
        log.info("Explorer ড্রাইভ আইকন (%s, %s): %s:", mode, hex_color, letter)
        return None

    def restore(self, letter: str) -> str | None:
        letter = letter.upper()
        row = self.get(letter)
        if row is None:
            return "dr_err_not_customized"
        try:
            if row["original_icon"]:
                self._write_registry_icon(letter, row["original_icon"])
            else:
                self._delete_registry_icon(letter)
        except OSError as exc:
            log.warning("ড্রাইভ আইকন ফেরানো যায়নি %s: %s", letter, exc)
            return "dr_err_icon"
        self._delete_old_files(letter)
        self.db.execute("DELETE FROM drive_icon_customizations WHERE drive_letter = ?", (letter,))
        _refresh_explorer()
        log.info("Explorer ড্রাইভ আইকন আগের অবস্থায়: %s:", letter)
        return None

    def restore_all(self) -> int:
        return sum(1 for row in self.list_all() if self.restore(row["drive_letter"]) is None)

    def update_auto(self, drives: list, band_colors: dict[str, str]) -> bool:
        """'auto' ধরনের আইকনগুলোর রং বর্তমান ফাঁকা জায়গার সঙ্গে মেলানো। কিছু বদলালে True।"""
        changed = False
        by_letter = {d.letter: d for d in drives}
        for row in self.list_all():
            drive = by_letter.get(row["drive_letter"])
            if row["mode"] != "auto" or drive is None or not drive.ready:
                continue
            want = band_colors.get(drive.band, "#FFB800").upper()
            if want != row["color_hex"].upper():
                if self.apply(drive.letter, "auto", want, drive.kind) is None:
                    changed = True
        return changed

    def repair(self, drives: list) -> int:
        """রেকর্ড আছে কিন্তু রেজিস্ট্রি বা আইকন ফাইল মেলে না (যেমন রিস্টোরের পরে, বা
        drive_icons ফোল্ডার মুছে গেলে) — আবার তৈরি করা। ঠিক করা সংখ্যা ফেরত দেয়।"""
        if not IS_WINDOWS:
            return 0
        kinds = {d.letter: d.kind for d in drives}
        fixed = 0
        for row in self.list_all():
            expected = str(self.icons_dir / row["icon_file"])
            if self.read_registry_icon(row["drive_letter"]) != expected or not Path(expected).is_file():
                kind = kinds.get(row["drive_letter"], "ssd")
                if self.apply(row["drive_letter"], row["mode"], row["color_hex"], kind) is None:
                    fixed += 1
        if fixed:
            log.info("%s টি ড্রাইভ আইকন আবার তৈরি করা হয়েছে", fixed)
        return fixed

    def _delete_old_files(self, letter: str, keep: str | None = None) -> None:
        for f in self.icons_dir.glob(f"{ICON_PREFIX}{letter}-*.ico"):
            if f.name != keep:
                try:
                    f.unlink()
                except OSError:
                    pass   # Explorer এখনও খুলে রাখলে পরে মুছে যাবে
