"""BackupController — QML-এ 'Backup' নামে পাওয়া যায়।

- ব্যাকআপ তৈরি (আলাদা থ্রেডে — বড় ছবির সংগ্রহেও UI আটকায় না)
- রিস্টোর: ফাইল যাচাই → নিশ্চিতকরণ → নিরাপত্তা ব্যাকআপ → রিস্টোর → অ্যাপ রিস্টার্ট
- সাপ্তাহিক স্বয়ংক্রিয় ব্যাকআপ (শুধু সেটিংস/ডেটাবেস; সর্বশেষ ৩টি রাখা হয়)
- ইতিহাস (backup_history টেবিল)
"""

import logging
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.core.paths import DATABASE_PATH, USER_DATA_DIR, USER_WALLPAPER_DIR
from app.core.restart import restart_app
from app.database.connection import Database
from app.database.migrations import current_version, run_migrations
from app.services import backup_service as bs
from app.services.drive_service import format_bytes
from app.services.settings_service import SettingsService

log = logging.getLogger(__name__)

BACKUP_DIR = USER_DATA_DIR / "backups"
AUTO_INTERVAL = timedelta(days=7)


def _to_path(url) -> Path | None:
    if isinstance(url, QUrl):
        local = url.toLocalFile()
    else:
        text = str(url)
        local = QUrl(text).toLocalFile() if text.startswith("file:") else text
    return Path(local) if local else None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class BackupController(QObject):
    historyChanged = Signal()
    busyChanged = Signal()
    pendingChanged = Signal()
    settingsChanged = Signal()
    notify = Signal(str, "QVariantList")
    _done = Signal(object)                      # worker থ্রেড → মূল থ্রেড

    def __init__(self, db: Database, settings: SettingsService, parent: QObject | None = None):
        super().__init__(parent)
        self._db = db
        self._settings = settings
        self._busy = False
        self._pending: dict | None = None
        self._pending_path: Path | None = None
        self._done.connect(self._on_done)
        # অ্যাপ চালুর ৩০ সেকেন্ড পরে স্বয়ংক্রিয় ব্যাকআপ দরকার কি না দেখা (চালু হওয়া ধীর না করতে)
        QTimer.singleShot(30_000, self.checkAutoBackup)

    # ================= Property =================
    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property("QVariantList", notify=historyChanged)
    def history(self):
        rows = self._db.fetchall("SELECT * FROM backup_history ORDER BY id DESC LIMIT 20")
        return [{
            "id": r["id"], "kind": r["kind"], "path": r["file_path"], "name": Path(r["file_path"]).name,
            "sizeText": format_bytes(r["size"]) if r["size"] else "", "createdAt": r["created_at"],
            "exists": Path(r["file_path"]).is_file(), "note": r["note"] or "",
        } for r in rows]

    @Property("QVariantMap", notify=historyChanged)
    def wallpaperInfo(self):
        count, size = bs.wallpaper_stats(USER_WALLPAPER_DIR)
        return {"count": count, "sizeText": format_bytes(size)}

    @Property("QVariantMap", notify=pendingChanged)
    def pending(self):
        if not self._pending:
            return {}
        m = self._pending
        return {
            "fileName": m.get("file_name", ""), "sizeText": format_bytes(m.get("file_size", 0)),
            "createdAt": m.get("created_at", ""), "appVersion": m.get("app_version", ""),
            "wallpaperCount": m.get("wallpaper_count", 0), "includesWallpapers": bool(m.get("includes_wallpapers")),
        }

    @Property(bool, notify=settingsChanged)
    def autoEnabled(self):
        return bool(self._settings.get("auto_backup_enabled"))

    @Property(str, notify=settingsChanged)
    def lastAutoAt(self):
        return self._settings.get("last_auto_backup_at") or ""

    @Property(str, constant=True)
    def backupFolder(self):
        return str(BACKUP_DIR)

    @Property(str, constant=True)
    def defaultFileName(self):
        return bs.default_name()

    # ================= সহায়ক =================
    def _record(self, kind: str, path: str, size: int = 0, note: str = "") -> None:
        self._db.execute(
            "INSERT INTO backup_history (kind, file_path, size, note, created_at) VALUES (?, ?, ?, ?, ?)",
            (kind, path, size, note, _now()),
        )
        self.historyChanged.emit()

    def _set_busy(self, value: bool) -> None:
        self._busy = value
        self.busyChanged.emit()

    def _run(self, kind: str, dest: Path, include_wallpapers: bool) -> None:
        def work():
            try:
                result = bs.create_backup(DATABASE_PATH, USER_WALLPAPER_DIR, dest, include_wallpapers)
                self._done.emit((kind, result, None))
            except Exception as exc:          # ডিস্ক পূর্ণ, অনুমতি নেই ইত্যাদি
                log.exception("ব্যাকআপ ব্যর্থ")
                self._done.emit((kind, None, str(exc)))
        self._set_busy(True)
        threading.Thread(target=work, daemon=True).start()

    def _on_done(self, payload) -> None:
        kind, result, error = payload
        self._set_busy(False)
        if error:
            self.notify.emit("bk_err_create", [])
            return
        self._record(kind, result["path"], result["size"])
        if kind == "auto":
            self._settings.set("last_auto_backup_at", _now())
            bs.prune_auto_backups(BACKUP_DIR)
            self.settingsChanged.emit()
        else:
            self.notify.emit("bk_n_created", [Path(result["path"]).name])

    # ================= ব্যাকআপ =================
    @Slot("QVariant", bool)
    def createBackup(self, url, include_wallpapers: bool):
        dest = _to_path(url)
        if dest is None or self._busy:
            return
        if dest.suffix.lower() != bs.BACKUP_EXT:
            dest = dest.with_suffix(bs.BACKUP_EXT)
        self._run("manual", dest, include_wallpapers)

    @Slot(bool)
    def setAutoEnabled(self, enabled: bool):
        self._settings.set("auto_backup_enabled", bool(enabled))
        self.settingsChanged.emit()
        if enabled:
            self.checkAutoBackup()

    @Slot()
    def checkAutoBackup(self):
        if not self._settings.get("auto_backup_enabled") or self._busy:
            return
        last = self._settings.get("last_auto_backup_at")
        try:
            due = not last or datetime.fromisoformat(last) + AUTO_INTERVAL <= datetime.now(timezone.utc)
        except ValueError:
            due = True
        if due:
            self._run("auto", BACKUP_DIR / bs.default_name("GoldenGlass-Auto"), include_wallpapers=False)

    @Slot()
    def openBackupFolder(self):
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(BACKUP_DIR)))

    # ================= রিস্টোর =================
    @Slot("QVariant")
    def inspectRestore(self, url):
        """ফাইল যাচাই করে নিশ্চিতকরণের জন্য তথ্য দেখানো (এখনও কিছু বদলায় না)।"""
        path = _to_path(url)
        try:
            self._pending = bs.inspect_backup(path, current_version(self._db)) if path else None
            self._pending_path = path
        except bs.BackupError as exc:
            self._pending, self._pending_path = None, None
            self.notify.emit(str(exc), [])
        self.pendingChanged.emit()

    @Slot()
    def cancelRestore(self):
        self._pending, self._pending_path = None, None
        self.pendingChanged.emit()

    @Slot()
    def confirmRestore(self):
        if not self._pending_path or self._busy:
            return
        path = self._pending_path
        # ১. বর্তমান অবস্থার নিরাপত্তা ব্যাকআপ (ডেটাবেস — ছবি রিস্টোরে মোছা হয় না)
        try:
            safety = bs.create_backup(DATABASE_PATH, USER_WALLPAPER_DIR,
                                      BACKUP_DIR / bs.default_name("GoldenGlass-BeforeRestore"), False)
        except Exception:
            log.exception("নিরাপত্তা ব্যাকআপ ব্যর্থ — রিস্টোর বাতিল")
            self.notify.emit("bk_err_safety", [])
            return
        # ২. রিস্টোর
        try:
            manifest = bs.restore_backup(path, self._db.conn, USER_WALLPAPER_DIR, current_version(self._db))
        except bs.BackupError as exc:
            self.notify.emit(str(exc), [])
            return
        except Exception:
            log.exception("রিস্টোর ব্যর্থ")
            self.notify.emit("bk_err_restore", [])
            return
        # ৩. পুরনো ভার্সনের ব্যাকআপ হলে নতুন টেবিল যোগ, ইতিহাসে লেখা, রিস্টার্টের পর বার্তা
        #    (ইতিহাস রিস্টোরের পরে লেখা — নইলে রিস্টোর করা ডেটাবেস সেটি মুছে দিত)
        run_migrations(self._db)
        self._record("safety", safety["path"], safety["size"])
        self._record("restore", str(path), path.stat().st_size if path.exists() else 0,
                     manifest.get("created_at", ""))
        self._settings.set("pending_notice", "bk_n_restored")
        self._pending, self._pending_path = None, None
        restart_app()
