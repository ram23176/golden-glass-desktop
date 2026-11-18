"""SystemController — QML-এ 'System' নামে পাওয়া যায়।

- Windows-এর সঙ্গে চালু হওয়া (রেজিস্ট্রির Run key — সেটিই আসল অবস্থা)
- Restore Default: সব অ্যাপ সেটিংস ডিফল্টে ফিরিয়ে অ্যাপ রিস্টার্ট
"""

import logging

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.core.restart import restart_app
from app.services import startup_service
from app.services.settings_service import SettingsService

log = logging.getLogger(__name__)


class SystemController(QObject):
    startupChanged = Signal()
    notify = Signal(str, "QVariantList")

    def __init__(self, settings: SettingsService, parent: QObject | None = None):
        super().__init__(parent)
        self._settings = settings
        try:
            startup_service.refresh_command()      # অ্যাপের ফোল্ডার বদলালেও স্টার্টআপ কাজ করবে
        except OSError as exc:
            log.warning("স্টার্টআপ কমান্ড হালনাগাদ ব্যর্থ: %s", exc)

    @Property(bool, constant=True)
    def startupSupported(self):
        return startup_service.IS_WINDOWS

    @Property(str, notify=startupChanged)
    def startupStatus(self):
        return startup_service.status()

    @Slot(bool)
    def setStartWithWindows(self, enabled: bool):
        try:
            startup_service.enable() if enabled else startup_service.disable()
        except OSError as exc:
            log.warning("স্টার্টআপ পরিবর্তন ব্যর্থ: %s", exc)
            self.notify.emit("st_err_startup", [])
        self.startupChanged.emit()

    @Slot()
    def refreshStartup(self):
        self.startupChanged.emit()

    @Slot()
    def openStartupSettings(self):
        QDesktopServices.openUrl(QUrl("ms-settings:startupapps"))

    @Slot()
    def restoreDefaults(self):
        """শুধু অ্যাপের সেটিংস ডিফল্টে। ওয়ালপেপার, কাস্টম থিম, ফোল্ডার রঙের রেকর্ড,
        উইজেটের শর্টকাট, স্টার্টআপ ও Right-click মেনু অক্ষত থাকে।"""
        self._settings.reset_all()
        self._settings.set("pending_notice", "st_n_defaults")
        log.info("সব সেটিংস ডিফল্টে ফেরানো হয়েছে — রিস্টার্ট")
        if not restart_app():
            self.notify.emit("st_n_defaults_manual", [])
