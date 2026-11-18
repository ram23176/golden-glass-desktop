"""AppController — QML-এ 'App' নামে পাওয়া যায়।

ভাষা, ডার্ক মোড, অ্যানিমেশন, পারফরম্যান্স মোড ও বর্তমান ওয়ালপেপার
নিয়ন্ত্রণ করে। প্রতিটি পরিবর্তন সঙ্গে সঙ্গে SQLite-এ সংরক্ষিত হয়।
"""

import logging

from PySide6.QtCore import Property, QCoreApplication, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.core import app_info
from app.core.i18n import SUPPORTED_LANGUAGES, get_strings
from app.core.paths import USER_DATA_DIR
from app.services import wallpaper_reader
from app.services.settings_service import SettingsService

log = logging.getLogger(__name__)


class AppController(QObject):
    languageChanged = Signal()
    darkModeChanged = Signal()
    animationsEnabledChanged = Signal()
    performanceModeChanged = Signal()
    wallpaperChanged = Signal()
    minimizeToTrayChanged = Signal()
    trayAvailableChanged = Signal()
    hiddenToTray = Signal()
    navigateRequested = Signal(str)        # Python থেকে পেজ বদলানো (যেমন Explorer মেনু থেকে)

    def __init__(self, settings: SettingsService, parent: QObject | None = None):
        super().__init__(parent)
        self._settings = settings
        lang = settings.get("language")
        self._language = lang if lang in SUPPORTED_LANGUAGES else "bn"
        self._dark_mode = bool(settings.get("dark_mode"))
        self._animations = bool(settings.get("animations_enabled"))
        self._performance = bool(settings.get("performance_mode"))
        self._minimize_to_tray = bool(settings.get("minimize_to_tray"))
        self._start_minimized = bool(settings.get("start_minimized"))
        self._notifications = bool(settings.get("notifications_enabled"))
        self._tray_available = False

        self._wallpaper_sig = wallpaper_reader.wallpaper_signature()
        self._wallpaper_version = 0

    # ---------- স্থায়ী তথ্য ----------
    @Property(str, constant=True)
    def appName(self):
        return app_info.APP_NAME

    @Property(str, constant=True)
    def appVersion(self):
        return app_info.APP_VERSION

    @Property(str, constant=True)
    def appEdition(self):
        return app_info.APP_EDITION

    @Property(str, constant=True)
    def publisher(self):
        return app_info.PUBLISHER

    @Property(str, constant=True)
    def dataDir(self):
        return str(USER_DATA_DIR)

    # ---------- ভাষা ----------
    @Property(str, notify=languageChanged)
    def language(self):
        return self._language

    @Property("QVariantMap", notify=languageChanged)
    def strings(self):
        return get_strings(self._language)

    @Slot(str)
    def setLanguage(self, lang: str):
        if lang not in SUPPORTED_LANGUAGES or lang == self._language:
            return
        self._language = lang
        self._settings.set("language", lang)
        log.info("ভাষা পরিবর্তন: %s", lang)
        self.languageChanged.emit()

    @Slot()
    def toggleLanguage(self):
        self.setLanguage("en" if self._language == "bn" else "bn")

    # ---------- ডার্ক মোড ----------
    def _get_dark(self):
        return self._dark_mode

    def _set_dark(self, value: bool):
        if value == self._dark_mode:
            return
        self._dark_mode = value
        self._settings.set("dark_mode", value)
        self.darkModeChanged.emit()

    darkMode = Property(bool, _get_dark, _set_dark, notify=darkModeChanged)

    # ---------- অ্যানিমেশন ----------
    def _get_anim(self):
        return self._animations

    def _set_anim(self, value: bool):
        if value == self._animations:
            return
        self._animations = value
        self._settings.set("animations_enabled", value)
        self.animationsEnabledChanged.emit()

    animationsEnabled = Property(bool, _get_anim, _set_anim, notify=animationsEnabledChanged)

    # ---------- পারফরম্যান্স মোড ----------
    def _get_perf(self):
        return self._performance

    def _set_perf(self, value: bool):
        if value == self._performance:
            return
        self._performance = value
        self._settings.set("performance_mode", value)
        self.performanceModeChanged.emit()

    performanceMode = Property(bool, _get_perf, _set_perf, notify=performanceModeChanged)

    # ---------- বর্তমান Windows ওয়ালপেপার ----------
    def current_wallpaper_path(self):
        return wallpaper_reader.current_wallpaper_path()

    @Property(str, notify=wallpaperChanged)
    def wallpaperSource(self):
        """QML Image-এর source। ভার্সন নম্বর বদলালে QML নতুন করে ছবি লোড করে।"""
        if self._wallpaper_sig is None:
            return ""
        return f"image://wallpaper/current/{self._wallpaper_version}"

    @Slot()
    def refreshWallpaper(self):
        sig = wallpaper_reader.wallpaper_signature()
        if sig != self._wallpaper_sig:
            self._wallpaper_sig = sig
            self._wallpaper_version += 1
            self.wallpaperChanged.emit()

    @Slot()
    def refreshWallpaperSoon(self):
        """ওয়ালপেপার বদলানোর পর Windows ফাইল লিখতে ১–২ সেকেন্ড নেয়,
        তাই কয়েকবার একটু দেরিতে যাচাই করা হয়।"""
        for delay in (600, 1500, 3000):
            QTimer.singleShot(delay, self.refreshWallpaper)

    # ---------- System Tray ও বন্ধ করা ----------
    def set_tray_available(self, available: bool) -> None:
        self._tray_available = available
        self.trayAvailableChanged.emit()

    @Property(bool, notify=trayAvailableChanged)
    def trayAvailable(self):
        return self._tray_available

    def _get_tray(self):
        return self._minimize_to_tray

    def _set_tray(self, value: bool):
        if value == self._minimize_to_tray:
            return
        self._minimize_to_tray = value
        self._settings.set("minimize_to_tray", value)
        self.minimizeToTrayChanged.emit()

    minimizeToTray = Property(bool, _get_tray, _set_tray, notify=minimizeToTrayChanged)

    # ---------- Windows-এর সঙ্গে চালু হলে শুধু Tray-তে ----------
    startMinimizedChanged = Signal()

    def _get_start_min(self):
        return self._start_minimized

    def _set_start_min(self, value: bool):
        if value != self._start_minimized:
            self._start_minimized = value
            self._settings.set("start_minimized", value)
            self.startMinimizedChanged.emit()

    startMinimized = Property(bool, _get_start_min, _set_start_min, notify=startMinimizedChanged)

    # ---------- Desktop Notifications (Windows-এর নোটিফিকেশন বার্তা) ----------
    notificationsEnabledChanged = Signal()

    def _get_notif(self):
        return self._notifications

    def _set_notif(self, value: bool):
        if value != self._notifications:
            self._notifications = value
            self._settings.set("notifications_enabled", value)
            self.notificationsEnabledChanged.emit()

    notificationsEnabled = Property(bool, _get_notif, _set_notif, notify=notificationsEnabledChanged)

    @Slot()
    def notifyHiddenToTray(self):
        self.hiddenToTray.emit()

    @Slot()
    def exitApp(self):
        """সম্পূর্ণ বন্ধ — টাইমার, Tray সব থেমে যায়।"""
        log.info("উইন্ডো থেকে সম্পূর্ণ বন্ধ (Exit)")
        QCoreApplication.quit()

    # ---------- অন্যান্য ----------
    @Slot()
    def openDataFolder(self):
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(USER_DATA_DIR)))
