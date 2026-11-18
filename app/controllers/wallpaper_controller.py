"""WallpaperController — QML-এ 'Wallpapers' নামে পাওয়া যায়।

দায়িত্ব:
- গ্যালারি: ক্যাটাগরি ফিল্টার, সার্চ, Favorites, মুছে ফেলা/লুকানো
- ইমপোর্ট: আলাদা থ্রেডে ছবি যাচাই ও কপি (UI আটকায় না)
- প্রয়োগ: Windows ওয়ালপেপার সেট (সব মনিটর বা নির্দিষ্ট মনিটর)
- Auto Changer: নির্দিষ্ট সময় পরপর Sequential/Random পরিবর্তন,
  Next / Previous / Random / Pause-Resume
"""

import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot

from app.core.i18n import STRINGS
from app.models.wallpaper_model import WallpaperListModel
from app.services import windows_wallpaper
from app.services.settings_service import SettingsService
from app.services.wallpaper_library import (
    CATEGORIES, CATEGORY_KEYS, DEFAULT_IMPORT_CATEGORY, SUPPORTED_EXTENSIONS,
    ImportResult, WallpaperLibrary, pick_many, pick_next, prepare_import,
)
from app.utils.thumbnail_provider import ThumbnailProvider

log = logging.getLogger(__name__)

MIN_INTERVAL, MAX_INTERVAL = 1, 1440          # মিনিট (১ মিনিট – ২৪ ঘণ্টা)
ORDERS = ("sequential", "random")
MULTI_MODES = ("same", "different")
BACK_STACK_LIMIT = 50


class WallpaperController(QObject):
    categoriesChanged = Signal()
    filterChanged = Signal()
    settingsChanged = Signal()
    stateChanged = Signal()
    monitorsChanged = Signal()
    importChanged = Signal()
    revisionChanged = Signal()
    notify = Signal(str, "QVariantList")      # (i18n key, আর্গুমেন্ট) → QML Toast
    wallpaperApplied = Signal()

    _importProgress = Signal(int, int)        # worker থ্রেড → মূল থ্রেড
    _importFinished = Signal(object)

    def __init__(self, library: WallpaperLibrary, settings: SettingsService,
                 thumbs: ThumbnailProvider, parent: QObject | None = None):
        super().__init__(parent)
        self._lib = library
        self._settings = settings
        self._thumbs = thumbs
        self._model = WallpaperListModel(self)

        self._filter = "all"
        self._search = ""
        self._counts: dict[str, int] = {}
        self._revision = 0

        s = settings
        self._auto = bool(s.get("wallpaper_auto_enabled"))
        self._interval = self._clamp_interval(s.get("wallpaper_interval_minutes"))
        self._order = s.get("wallpaper_order") if s.get("wallpaper_order") in ORDERS else "sequential"
        self._fav_only = bool(s.get("wallpaper_favorites_only"))
        rot = s.get("wallpaper_rotation_category")
        self._rot_category = rot if rot == "all" or rot in CATEGORY_KEYS else "all"
        fit = s.get("wallpaper_fit")
        self._fit = fit if fit in windows_wallpaper.FIT_MODES else "fill"
        multi = s.get("wallpaper_multi_monitor")
        self._multi = multi if multi in MULTI_MODES else "same"
        self._current_id = s.get("wallpaper_current_id")
        self._last_changed = s.get("wallpaper_last_changed_at") or ""

        self._paused = False
        self._next_at = 0.0          # epoch milliseconds (QML-এর Date.now()-এর সঙ্গে তুলনীয়)
        self._monitors = windows_wallpaper.list_monitors()

        self._importing = False
        self._import_done = 0
        self._import_total = 0
        self._importProgress.connect(self._on_import_progress)
        self._importFinished.connect(self._on_import_finished)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_timer)

        # ডেটাবেস ও ফোল্ডার মিলিয়ে নেওয়া
        self._lib.ensure_categories()
        self._lib.sync_bundled()
        self._lib.prune_missing_user()
        if self._current_id is not None and self._lib.get(self._current_id) is None:
            self._current_id = None

        history = self._lib.recent_history_ids(BACK_STACK_LIMIT)
        while history and history[-1] == self._current_id:
            history.pop()
        self._back: list[int] = history

        self._reload()
        all_paths = [w["path"] for w in self._lib.query("all")]
        removed = self._thumbs.cleanup(all_paths)
        if removed:
            log.info("%s টি পুরনো thumbnail মোছা হয়েছে", removed)
        self._restart_timer()

    # ================= সহায়ক =================
    @staticmethod
    def _clamp_interval(value) -> int:
        try:
            return max(MIN_INTERVAL, min(MAX_INTERVAL, int(value)))
        except (TypeError, ValueError):
            return 5

    def _search_category_keys(self, text: str) -> list[str]:
        """সার্চের লেখা কোনো ক্যাটাগরির নামের (বাংলা বা ইংরেজি) সঙ্গে মিললে।"""
        t = text.lower()
        keys = []
        for key in CATEGORY_KEYS:
            names = [STRINGS[lang].get(f"cat_{key}", "") for lang in STRINGS]
            if any(t in n.lower() for n in names if n):
                keys.append(key)
        return keys

    def _reload(self) -> None:
        everything = self._lib.query("all")
        self._thumbs.set_index({w["id"]: w["path"] for w in everything})
        search = self._search.strip()
        rows = self._lib.query(self._filter, search, search_categories=self._search_category_keys(search) if search else None)
        self._model.set_rows(rows)
        self._model.set_current({self._current_id} if self._current_id is not None else set())
        self._counts = self._lib.counts()
        self.categoriesChanged.emit()
        self._bump()

    def _bump(self) -> None:
        self._revision += 1
        self.revisionChanged.emit()

    def _pool(self) -> list[int]:
        return self._lib.rotation_pool(self._rot_category, self._fav_only)

    def _restart_timer(self) -> None:
        if self._auto and not self._paused:
            ms = self._interval * 60_000
            self._timer.start(ms)
            self._next_at = time.time() * 1000 + ms
        else:
            self._timer.stop()
            self._next_at = 0.0
        self.stateChanged.emit()

    # ================= প্রয়োগ =================
    def _apply_one(self, wallpaper_id: int, monitor_id: str | None, reason: str, push: bool) -> bool:
        w = self._lib.get(wallpaper_id)
        if w is None:
            return False
        if not Path(w["path"]).is_file():
            self.notify.emit("n_file_missing", [w["title"]])
            self._lib.prune_missing_user()
            self._reload()
            return False
        if not windows_wallpaper.apply_wallpaper(w["path"], self._fit, monitor_id):
            self.notify.emit("n_apply_failed", [])
            return False

        if push and self._current_id is not None and self._current_id != wallpaper_id:
            self._back.append(self._current_id)
            del self._back[:-BACK_STACK_LIMIT]
        self._current_id = wallpaper_id
        self._last_changed = datetime.now(timezone.utc).isoformat()
        self._settings.set("wallpaper_current_id", wallpaper_id)
        self._settings.set("wallpaper_last_changed_at", self._last_changed)
        self._lib.record_history(wallpaper_id, reason, monitor_id)
        log.info("ওয়ালপেপার প্রয়োগ (%s): %s", reason, w["title"])
        return True

    def _after_apply(self, ids: set[int]) -> None:
        self._model.set_current(ids)
        self._bump()
        self.stateChanged.emit()
        self.wallpaperApplied.emit()

    def _advance(self, reason: str) -> bool:
        pool = self._pool()
        if not pool:
            if reason != "auto":
                self.notify.emit("n_pool_empty", [])
            return False

        if self._multi == "different" and len(self._monitors) > 1:
            ids = pick_many(pool, self._current_id, self._order, len(self._monitors))
            ok_ids = set()
            for i, (wid, mon) in enumerate(zip(ids, self._monitors)):
                if self._apply_one(wid, mon.device_id, reason, push=(i == 0)):
                    ok_ids.add(wid)
            if ok_ids:
                self._current_id = ids[0]
                self._settings.set("wallpaper_current_id", ids[0])
                self._after_apply(ok_ids)
            return bool(ok_ids)

        recent = self._back[-min(len(pool) // 2, 10):] if len(pool) > 2 else []
        wid = pick_next(pool, self._current_id, self._order, recent)
        if wid is not None and self._apply_one(wid, None, reason, push=True):
            self._after_apply({wid})
            return True
        return False

    def _on_timer(self) -> None:
        self._advance("auto")
        self._next_at = time.time() * 1000 + self._timer.interval()
        self.stateChanged.emit()

    # ================= QML Property =================
    @Property(QObject, constant=True)
    def model(self):
        return self._model

    @Property("QVariantList", notify=categoriesChanged)
    def categories(self):
        return [{"key": k, "group": g, "count": self._counts.get(k, 0)} for k, g in CATEGORIES]

    @Property(int, notify=categoriesChanged)
    def totalCount(self):
        return self._counts.get("all", 0)

    @Property(int, notify=categoriesChanged)
    def favoritesCount(self):
        return self._counts.get("favorites", 0)

    @Property(int, notify=categoriesChanged)
    def hiddenCount(self):
        return self._counts.get("hidden", 0)

    @Property(str, notify=filterChanged)
    def filterCategory(self):
        return self._filter

    @Property(str, notify=filterChanged)
    def searchText(self):
        return self._search

    @Property(int, notify=revisionChanged)
    def revision(self):
        return self._revision

    @Property(bool, notify=settingsChanged)
    def autoEnabled(self):
        return self._auto

    @Property(int, notify=settingsChanged)
    def intervalMinutes(self):
        return self._interval

    @Property(str, notify=settingsChanged)
    def order(self):
        return self._order

    @Property(bool, notify=settingsChanged)
    def favoritesOnly(self):
        return self._fav_only

    @Property(str, notify=settingsChanged)
    def rotationCategory(self):
        return self._rot_category

    @Property(str, notify=settingsChanged)
    def fitMode(self):
        return self._fit

    @Property(str, notify=settingsChanged)
    def multiMonitorMode(self):
        return self._multi

    @Property(bool, notify=stateChanged)
    def paused(self):
        return self._paused

    @Property(float, notify=stateChanged)
    def nextChangeAt(self):
        return self._next_at

    @Property(int, notify=stateChanged)
    def currentId(self):
        return self._current_id if self._current_id is not None else -1

    @Property(str, notify=stateChanged)
    def lastChangedAt(self):
        return self._last_changed

    @Property(int, notify=stateChanged)
    def poolSize(self):
        return len(self._pool())

    @Property("QVariantList", notify=monitorsChanged)
    def monitors(self):
        return [{"index": i, "width": m.width, "height": m.height} for i, m in enumerate(self._monitors)]

    @Property(bool, notify=importChanged)
    def importing(self):
        return self._importing

    @Property(int, notify=importChanged)
    def importDone(self):
        return self._import_done

    @Property(int, notify=importChanged)
    def importTotal(self):
        return self._import_total

    # ================= গ্যালারি =================
    @Slot(str)
    def setFilter(self, category: str):
        if category not in ("all", "favorites") and category not in CATEGORY_KEYS:
            category = "all"
        if category != self._filter:
            self._filter = category
            self.filterChanged.emit()
            self._reload()

    @Slot(str)
    def setSearch(self, text: str):
        if text != self._search:
            self._search = text
            self.filterChanged.emit()
            self._reload()

    @Slot(int, result="QVariantMap")
    def details(self, wallpaper_id: int):
        w = self._lib.get(wallpaper_id) if wallpaper_id >= 0 else None
        if w is None or w["hidden"]:
            return {}
        w["fileUrl"] = QUrl.fromLocalFile(w["path"]).toString()
        w["thumbUrl"] = f"image://thumb/{w['id']}"
        w["isCurrent"] = w["id"] == self._current_id
        return w

    @Slot(int)
    def toggleFavorite(self, wallpaper_id: int):
        w = self._lib.get(wallpaper_id)
        if w is None:
            return
        fav = not w["favorite"]
        self._lib.set_favorite(wallpaper_id, fav)
        self.notify.emit("n_fav_added" if fav else "n_fav_removed", [])
        if self._filter == "favorites" or self._fav_only:
            self._reload()
        else:
            self._model.update_favorite(wallpaper_id, fav)
            self._counts = self._lib.counts()
            self.categoriesChanged.emit()
            self._bump()
        self.stateChanged.emit()   # poolSize বদলাতে পারে

    @Slot(int)
    def removeWallpaper(self, wallpaper_id: int):
        result = self._lib.remove(wallpaper_id)
        if result is None:
            return
        self._back = [i for i in self._back if i != wallpaper_id]
        self.notify.emit("n_deleted" if result == "deleted" else "n_hidden", [])
        self._reload()
        self.stateChanged.emit()

    @Slot()
    def restoreHidden(self):
        n = self._lib.restore_hidden()
        self.notify.emit("n_restored", [n])
        self._reload()
        self.stateChanged.emit()

    @Slot(int, int)
    def applyWallpaper(self, wallpaper_id: int, monitor_index: int = -1):
        monitor_id = None
        if 0 <= monitor_index < len(self._monitors):
            monitor_id = self._monitors[monitor_index].device_id
        if self._apply_one(wallpaper_id, monitor_id, "manual", push=True):
            self._after_apply({wallpaper_id})
            self.notify.emit("n_applied", [])
            self._restart_timer()   # হাতে বদলালে পরের অটো পরিবর্তন আবার পূর্ণ সময় পরে

    @Slot()
    def refreshMonitors(self):
        self._monitors = windows_wallpaper.list_monitors()
        self.monitorsChanged.emit()

    # ================= Auto Changer নিয়ন্ত্রণ =================
    @Slot(bool)
    def setAutoEnabled(self, value: bool):
        if value == self._auto:
            return
        self._auto = value
        self._paused = False
        self._settings.set("wallpaper_auto_enabled", value)
        self.settingsChanged.emit()
        self._restart_timer()
        if value and not self._pool():
            self.notify.emit("n_pool_empty", [])

    @Slot(int)
    def setIntervalMinutes(self, minutes: int):
        minutes = self._clamp_interval(minutes)
        if minutes == self._interval:
            return
        self._interval = minutes
        self._settings.set("wallpaper_interval_minutes", minutes)
        self.settingsChanged.emit()
        self._restart_timer()

    @Slot(str)
    def setOrder(self, order: str):
        if order in ORDERS and order != self._order:
            self._order = order
            self._settings.set("wallpaper_order", order)
            self.settingsChanged.emit()

    @Slot(bool)
    def setFavoritesOnly(self, value: bool):
        if value != self._fav_only:
            self._fav_only = value
            self._settings.set("wallpaper_favorites_only", value)
            self.settingsChanged.emit()
            self.stateChanged.emit()

    @Slot(str)
    def setRotationCategory(self, category: str):
        if category != "all" and category not in CATEGORY_KEYS:
            return
        if category != self._rot_category:
            self._rot_category = category
            self._settings.set("wallpaper_rotation_category", category)
            self.settingsChanged.emit()
            self.stateChanged.emit()

    @Slot(str)
    def setFitMode(self, fit: str):
        if fit not in windows_wallpaper.FIT_MODES or fit == self._fit:
            return
        self._fit = fit
        self._settings.set("wallpaper_fit", fit)
        self.settingsChanged.emit()
        if self._current_id is not None:
            windows_wallpaper.apply_fit(fit)   # বর্তমান ওয়ালপেপারে সঙ্গে সঙ্গে প্রয়োগ

    @Slot(str)
    def setMultiMonitorMode(self, mode: str):
        if mode in MULTI_MODES and mode != self._multi:
            self._multi = mode
            self._settings.set("wallpaper_multi_monitor", mode)
            self.settingsChanged.emit()

    @Slot()
    def next(self):
        if self._advance("next"):
            self._restart_timer()

    @Slot()
    def randomNow(self):
        saved, self._order = self._order, "random"
        try:
            ok = self._advance("random")
        finally:
            self._order = saved
        if ok:
            self._restart_timer()

    @Slot()
    def previous(self):
        while self._back:
            wid = self._back.pop()
            if wid != self._current_id and self._lib.get(wid) is not None:
                if self._apply_one(wid, None, "previous", push=False):
                    self._after_apply({wid})
                    self._restart_timer()
                return
        self.notify.emit("n_no_previous", [])

    @Slot()
    def togglePause(self):
        if not self._auto:
            return
        self._paused = not self._paused
        self._restart_timer()

    # ================= ইমপোর্ট =================
    @staticmethod
    def _to_path(item) -> Path | None:
        if isinstance(item, QUrl):
            local = item.toLocalFile()
        else:
            text = str(item)
            local = QUrl(text).toLocalFile() if text.startswith("file:") else text
        return Path(local) if local else None

    @Slot("QVariantList", str)
    def importFiles(self, items, category: str):
        if self._importing:
            self.notify.emit("n_import_busy", [])
            return
        if category not in CATEGORY_KEYS:
            category = DEFAULT_IMPORT_CATEGORY

        paths: list[Path] = []
        for item in items:
            p = self._to_path(item)
            if p is None:
                continue
            if p.is_dir():   # ফোল্ডার টেনে আনলে তার ভেতরের ছবিগুলো
                paths.extend(sorted(f for f in p.iterdir()
                                    if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS))
            else:
                paths.append(p)
        if not paths:
            self.notify.emit("n_import_result", [0, 0])
            return

        self._importing = True
        self._import_done = 0
        self._import_total = len(paths)
        self.importChanged.emit()
        known = self._lib.known_sha1s()
        user_root = self._lib.user_dir
        threading.Thread(
            target=self._import_worker, args=(paths, category, known, user_root), daemon=True
        ).start()

    def _import_worker(self, paths, category, known, user_root):
        results = []
        for i, p in enumerate(paths, start=1):
            try:
                results.append(prepare_import(p, category, user_root, known))
            except Exception as exc:  # একটি ছবির সমস্যায় বাকিগুলো থামবে না
                log.exception("ইমপোর্ট ব্যর্থ: %s", p)
                results.append(ImportResult("error", str(p), message=str(exc)))
            self._importProgress.emit(i, len(paths))
        self._importFinished.emit((category, results))

    def _on_import_progress(self, done: int, total: int):
        self._import_done, self._import_total = done, total
        self.importChanged.emit()

    def _on_import_finished(self, payload):
        category, results = payload
        added = 0
        for r in results:
            if r.status == "added":
                self._lib.add_user(r, category)
                added += 1
        skipped = len(results) - added
        self._importing = False
        self.importChanged.emit()
        log.info("ইমপোর্ট শেষ: %s যোগ, %s বাদ", added, skipped)
        if added and self._filter not in ("all", category):
            self._filter = category
            self.filterChanged.emit()
        self._reload()
        self.stateChanged.emit()
        self.notify.emit("n_import_result", [added, skipped])
