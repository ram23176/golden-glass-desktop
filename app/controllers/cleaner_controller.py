"""CleanerController — QML-এ 'Cleaner' নামে পাওয়া যায় (RAM Cleaner পেজ ও Tray মেনু)।

- RAM পরিষ্কার: এক ক্লিকে, আলাদা থ্রেডে (UI আটকায় না)
- Junk ফাইল: ক্যাটাগরি অনুযায়ী স্ক্যান → নির্বাচন → মোছা; শেষে আবার স্ক্যান
- কোন ক্যাটাগরি নির্বাচিত, শেষ কবে পরিষ্কার হয়েছে ও মোট কত খালি হয়েছে — সেটিংসে থাকে
"""

import logging
import threading
from datetime import datetime, timezone

from PySide6.QtCore import Property, QObject, Signal, Slot

from app.services import cleaner_service as cs
from app.services.drive_service import format_bytes
from app.services.settings_service import SettingsService

log = logging.getLogger(__name__)


class CleanerController(QObject):
    stateChanged = Signal()
    notify = Signal(str, "QVariantList")
    _scanDone = Signal(object)
    _cleanDone = Signal(object)
    _memDone = Signal(object)

    def __init__(self, settings: SettingsService, parent: QObject | None = None):
        super().__init__(parent)
        self._settings = settings
        saved = settings.get("cleaner_selected")
        self._selected = set(saved) & set(cs.CATEGORIES) if isinstance(saved, list) else set(cs.CATEGORIES)
        self._results: dict[str, cs.ScanResult] = {}
        self._scanning = False
        self._cleaning = False
        self._mem_busy = False
        self._mem_last = ""
        self._scanDone.connect(self._on_scan)
        self._cleanDone.connect(self._on_clean)
        self._memDone.connect(self._on_mem)

    # ================= থ্রেড =================
    @staticmethod
    def _run(target, done: Signal) -> None:
        def work():
            try:
                done.emit(target())
            except Exception:           # কোনো সমস্যায় পেজ যেন "চলছে…" অবস্থায় আটকে না থাকে
                log.exception("Cleaner-এর কাজ ব্যর্থ")
                done.emit(None)
        threading.Thread(target=work, daemon=True).start()

    # ================= স্ক্যান =================
    @Slot()
    def scan(self):
        if self._scanning or self._cleaning:
            return
        self._scanning = True
        self.stateChanged.emit()
        self._run(lambda: {k: cs.scan(k) for k in cs.CATEGORIES}, self._scanDone)

    @Slot()
    def ensureScanned(self):
        """পেজ প্রথমবার খুললে।"""
        if not self._results:
            self.scan()

    def _on_scan(self, results) -> None:
        self._scanning = False
        if results is not None:
            self._results = results
        self.stateChanged.emit()

    # ================= মোছা =================
    @Slot()
    def clean(self):
        keys = [k for k in cs.CATEGORIES if k in self._selected]
        if not keys:
            self.notify.emit("cl_n_none_selected", [])
            return
        if self._scanning or self._cleaning:
            return
        self._cleaning = True
        self.stateChanged.emit()
        self._run(lambda: [cs.clean(k) for k in keys], self._cleanDone)

    def _on_clean(self, results) -> None:
        self._cleaning = False
        if results is None:
            self.notify.emit("cl_err_failed", [])
            self.stateChanged.emit()
            return
        freed = sum(r.freed for r in results)
        skipped = sum(r.skipped for r in results)
        self._settings.set("cleaner_last", datetime.now(timezone.utc).isoformat())
        self._settings.set("cleaner_total_freed", int(self._settings.get("cleaner_total_freed") or 0) + freed)
        self.notify.emit("cl_n_cleaned", [format_bytes(freed)])
        if skipped:
            self.notify.emit("cl_n_skipped", [skipped])
        self.stateChanged.emit()
        self.scan()                     # কী বাকি রইল তা দেখাতে

    # ================= নির্বাচন =================
    @Slot(str, bool)
    def setSelected(self, key: str, selected: bool):
        if key not in cs.CATEGORIES:
            return
        (self._selected.add if selected else self._selected.discard)(key)
        self._settings.set("cleaner_selected", [k for k in cs.CATEGORIES if k in self._selected])
        self.stateChanged.emit()

    # ================= RAM =================
    @Slot()
    def cleanMemory(self):
        if self._mem_busy:
            return
        self._mem_busy = True
        self.stateChanged.emit()
        self._run(cs.trim_memory, self._memDone)

    def _on_mem(self, result) -> None:
        self._mem_busy = False
        if result is None:
            self.notify.emit("cl_err_failed", [])
        else:
            count, freed = result
            self._mem_last = format_bytes(freed)
            self.notify.emit("cl_n_mem_done", [self._mem_last, count])
        self.stateChanged.emit()

    # ================= QML Property =================
    @Property("QVariantList", notify=stateChanged)
    def categories(self):
        out = []
        for k in cs.CATEGORIES:
            r = self._results.get(k)
            out.append({
                "key": k,
                "selected": k in self._selected,
                "scanned": r is not None,
                "files": r.files if r else 0,
                "size": float(r.size) if r else 0.0,
                "sizeText": format_bytes(r.size) if r else "",
            })
        return out

    def _selected_size(self) -> int:
        return sum(r.size for k, r in self._results.items() if k in self._selected)

    @Property(str, notify=stateChanged)
    def selectedSizeText(self):
        return format_bytes(self._selected_size())

    @Property(float, notify=stateChanged)
    def selectedSize(self):
        return float(self._selected_size())

    @Property(str, notify=stateChanged)
    def foundSizeText(self):
        return format_bytes(sum(r.size for r in self._results.values()))

    @Property(bool, notify=stateChanged)
    def scanned(self):
        return bool(self._results)

    @Property(bool, notify=stateChanged)
    def scanning(self):
        return self._scanning

    @Property(bool, notify=stateChanged)
    def cleaning(self):
        return self._cleaning

    @Property(bool, notify=stateChanged)
    def memBusy(self):
        return self._mem_busy

    @Property(str, notify=stateChanged)
    def memLastText(self):
        return self._mem_last

    @Property(str, notify=stateChanged)
    def lastCleanAt(self):
        return self._settings.get("cleaner_last") or ""

    @Property(str, notify=stateChanged)
    def totalFreedText(self):
        return format_bytes(int(self._settings.get("cleaner_total_freed") or 0))
