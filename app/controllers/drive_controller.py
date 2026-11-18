"""DriveController — QML-এ 'Drives' নামে পাওয়া যায়।

দুটি আলাদা ফিচার:
1. অ্যাপের নিজস্ব Drive Monitor — কার্ড, রঙিন বার, স্বয়ংক্রিয়/নিজস্ব রং
2. File Explorer-এর আসল ড্রাইভ আইকন — DriveIconService দিয়ে

তথ্য সংগ্রহ আলাদা থ্রেডে চলে (নেটওয়ার্ক ড্রাইভ ধীর হলেও UI আটকায় না)।
পেজ খোলা থাকলে প্রতি ৩ সেকেন্ডে, না থাকলে প্রতি ১ মিনিটে হালনাগাদ —
USB লাগালে/খুললে নিজে থেকেই তালিকা বদলায়।
"""

import logging
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.database.connection import Database
from app.services.drive_icon_service import DriveIconService
from app.services.drive_service import BANDS, DEFAULT_BAND_COLORS, DriveInfo, format_bytes, list_drives
from app.services.folder_icon_renderer import normalize_hex
from app.services.settings_service import SettingsService
from app.utils.folder_icon_provider import encode_path

log = logging.getLogger(__name__)

FAST_MS = 3_000
SLOW_MS = 60_000


class DriveController(QObject):
    drivesChanged = Signal()
    settingsChanged = Signal()
    notify = Signal(str, "QVariantList")
    _snapshotReady = Signal(object)

    def __init__(self, db: Database, settings: SettingsService, icons: DriveIconService,
                 parent: QObject | None = None):
        super().__init__(parent)
        self._db = db
        self._settings = settings
        self._icons = icons
        self._drives: list[DriveInfo] = []
        self._signature = None
        self._busy = False
        self._shell_version = 0
        self._updated_at = ""
        self._band_colors = self._load_band_colors()

        self._snapshotReady.connect(self._on_snapshot)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(SLOW_MS)
        # প্রথমবার সরাসরি (দ্রুত), যাতে অ্যাপ খুলেই তথ্য থাকে
        self._on_snapshot(self._collect())
        if self._icons.repair(self._drives):
            self._shell_version += 1

    # ================= সংগ্রহ =================
    @staticmethod
    def _collect() -> list[DriveInfo]:
        try:
            return list_drives()
        except Exception:   # কোনো একটি ড্রাইভের সমস্যায় পুরো মনিটর যেন বন্ধ না হয়
            log.exception("ড্রাইভের তথ্য পড়া যায়নি")
            return []

    @Slot()
    def refresh(self):
        if self._busy:
            return
        self._busy = True
        threading.Thread(target=lambda: self._snapshotReady.emit(self._collect()), daemon=True).start()

    def _on_snapshot(self, drives: list[DriveInfo]) -> None:
        self._busy = False
        self._updated_at = datetime.now().isoformat(timespec="seconds")
        signature = [(d.letter, d.label, d.ready, d.total, d.free // (1024 * 1024)) for d in drives]
        old_letters = {d.letter for d in self._drives}
        self._drives = drives
        if self._icons.update_auto(drives, self._band_colors):
            self._shell_version += 1
            signature.append(("icons", self._shell_version))
        if signature != self._signature:
            new = {d.letter for d in drives} - old_letters
            if self._signature is not None and new:
                self.notify.emit("dr_n_new_drive", [", ".join(sorted(f"{x}:" for x in new))])
            self._signature = signature
            self.drivesChanged.emit()

    @Slot(bool)
    def setActive(self, active: bool):
        """পেজ দেখা গেলে দ্রুত হালনাগাদ, নইলে ধীরে (CPU বাঁচাতে)।"""
        self._timer.setInterval(FAST_MS if active else SLOW_MS)
        if active:
            self.refresh()

    # ================= রং =================
    def _load_band_colors(self) -> dict[str, str]:
        saved = self._settings.get("drive_band_colors") or {}
        return {b: normalize_hex(saved.get(b, "")) or DEFAULT_BAND_COLORS[b] for b in BANDS}

    def _monitor_colors(self) -> dict[str, str]:
        rows = self._db.fetchall("SELECT drive_letter, monitor_color FROM drive_preferences")
        return {r["drive_letter"]: r["monitor_color"] for r in rows if r["monitor_color"]}

    def _entry(self, d: DriveInfo, custom: dict[str, str], icon_rows: dict[str, dict]) -> dict:
        auto_color = self._band_colors[d.band]
        bar = custom.get(d.letter) or auto_color
        icon = icon_rows.get(d.letter)
        return {
            "letter": d.letter,
            "root": d.root,
            "label": d.label,
            "fs": d.fs,
            "driveType": d.drive_type,
            "kind": d.kind,
            "bus": d.bus,
            "model": d.model,
            "ready": d.ready,
            "isSystem": d.is_system,
            "total": float(d.total),
            "used": float(d.used),
            "free": float(d.free),
            "totalText": format_bytes(d.total),
            "usedText": format_bytes(d.used),
            "freeText": format_bytes(d.free),
            "usedPercent": round(d.used_percent, 1),
            "freePercent": round(d.free_percent, 1),
            "band": d.band,
            "autoColor": auto_color,
            "customColor": custom.get(d.letter, ""),
            "barColor": bar,
            "iconUrl": f"image://driveicon/{bar.lstrip('#')}/{d.kind}",
            "explorerMode": icon["mode"] if icon else "",
            "explorerColor": icon["color_hex"] if icon else "",
            "shellIconUrl": f"image://shellicon/{encode_path(d.root)}/{self._shell_version}",
        }

    # ================= QML Property =================
    @Property("QVariantList", notify=drivesChanged)
    def drives(self):
        custom = self._monitor_colors()
        icon_rows = {r["drive_letter"]: r for r in self._icons.list_all()}
        return [self._entry(d, custom, icon_rows) for d in self._drives]

    @Property("QVariantMap", notify=drivesChanged)
    def summary(self):
        ready = [d for d in self._drives if d.ready and d.total]
        total = sum(d.total for d in ready)
        free = sum(d.free for d in ready)
        return {
            "count": len(self._drives),
            "totalText": format_bytes(total),
            "freeText": format_bytes(free),
            "usedPercent": round(100 * (total - free) / total, 1) if total else 0,
            "lowCount": sum(1 for d in ready if d.band in ("low", "critical")),
            "updatedAt": self._updated_at,
        }

    @Property("QVariantMap", notify=settingsChanged)
    def bandColors(self):
        return dict(self._band_colors)

    @Property(int, notify=drivesChanged)
    def explorerIconCount(self):
        return len(self._icons.list_all())

    # ================= অ্যাপের মনিটরের রং =================
    @Slot(str, str)
    def setMonitorColor(self, letter: str, hex_color: str):
        """hex খালি দিলে আবার স্বয়ংক্রিয় রং।"""
        hex_color = normalize_hex(hex_color) if hex_color else None
        self._db.execute(
            """INSERT INTO drive_preferences (drive_letter, monitor_color, updated_at)
               VALUES (?, ?, datetime('now'))
               ON CONFLICT(drive_letter) DO UPDATE SET monitor_color = excluded.monitor_color,
                                                       updated_at = excluded.updated_at""",
            (letter.upper(), hex_color),
        )
        self.drivesChanged.emit()

    @Slot(str, str)
    def setBandColor(self, band: str, hex_color: str):
        hex_color = normalize_hex(hex_color)
        if band not in BANDS or not hex_color:
            return
        self._band_colors[band] = hex_color
        self._settings.set("drive_band_colors", self._band_colors)
        self.settingsChanged.emit()
        self._after_band_change()

    @Slot()
    def resetBandColors(self):
        self._band_colors = dict(DEFAULT_BAND_COLORS)
        self._settings.set("drive_band_colors", self._band_colors)
        self.settingsChanged.emit()
        self._after_band_change()

    def _after_band_change(self) -> None:
        if self._icons.update_auto(self._drives, self._band_colors):
            self._shell_version += 1
        self.drivesChanged.emit()

    @Slot(str)
    def openDrive(self, letter: str):
        root = f"{letter.upper()}:\\"
        if Path(root).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(root))

    # ================= File Explorer-এর ড্রাইভ আইকন =================
    def _drive(self, letter: str) -> DriveInfo | None:
        return next((d for d in self._drives if d.letter == letter.upper()), None)

    @Slot(str, str, str)
    def applyExplorerIcon(self, letter: str, mode: str, hex_color: str):
        drive = self._drive(letter)
        if drive is None:
            return
        if mode == "auto":
            hex_color = self._band_colors[drive.band]
        hex_color = normalize_hex(hex_color) or "#FFB800"
        err = self._icons.apply(drive.letter, "auto" if mode == "auto" else "color", hex_color, drive.kind)
        self._shell_version += 1
        self.drivesChanged.emit()
        self.notify.emit(err or "dr_n_icon_applied", [f"{drive.letter}:"])

    @Slot(str)
    def restoreExplorerIcon(self, letter: str):
        err = self._icons.restore(letter)
        self._shell_version += 1
        self.drivesChanged.emit()
        self.notify.emit(err or "dr_n_icon_restored", [f"{letter.upper()}:"])

    @Slot()
    def restoreAllExplorerIcons(self):
        n = self._icons.restore_all()
        self._shell_version += 1
        self.drivesChanged.emit()
        self.notify.emit("dr_n_icons_restored_all", [n])
