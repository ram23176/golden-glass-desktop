"""SystemMonitor — QML-এ 'SystemMonitor' নামে পাওয়া যায়।

প্রতি ২ সেকেন্ডে CPU/RAM/ডিস্ক/ব্যাটারি/নেটওয়ার্কের তথ্য আপডেট করে।
উইন্ডো Minimize থাকলে টাইমার থেমে যায় — অপ্রয়োজনে CPU খরচ হয় না।
"""

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from app.services.system_info_service import SystemInfoService, SystemSnapshot, format_speed


class SystemMonitor(QObject):
    updated = Signal()

    def __init__(self, interval_ms: int = 2000, parent: QObject | None = None):
        super().__init__(parent)
        self._service = SystemInfoService()
        self._snap = SystemSnapshot()
        self._timer = QTimer(self)
        self._timer.setInterval(interval_ms)
        self._timer.timeout.connect(self.refresh)
        # কে কে তথ্য চাইছে: মূল উইন্ডো দেখা যাচ্ছে কি না, সিস্টেম মনিটর উইজেট চালু কি না
        self._main_visible = True
        self._widget_active = False
        self.refresh()
        self._timer.start()

    @Slot()
    def refresh(self):
        self._snap = self._service.snapshot()
        self.updated.emit()

    def _update_running(self) -> None:
        needed = self._main_visible or self._widget_active
        if not needed:
            self._timer.stop()
        elif not self._timer.isActive():
            self.refresh()
            self._timer.start()

    @Slot(bool)
    def setPaused(self, paused: bool):
        """মূল উইন্ডো Minimize/লুকানো হলে True।"""
        self._main_visible = not paused
        self._update_running()

    @Slot(bool)
    def setWidgetActive(self, active: bool):
        """সিস্টেম মনিটর উইজেট চালু থাকলে মূল উইন্ডো লুকানো থাকলেও চলবে।"""
        self._widget_active = active
        self._update_running()

    @property
    def running(self) -> bool:
        return self._timer.isActive()

    # ---- QML property (সবগুলো 'updated' সিগনালে আপডেট হয়) ----
    @Property(float, notify=updated)
    def cpuPercent(self):
        return self._snap.cpu_percent

    @Property(int, notify=updated)
    def cpuCores(self):
        return self._snap.cpu_cores

    @Property(float, notify=updated)
    def ramPercent(self):
        return self._snap.ram_percent

    @Property(str, notify=updated)
    def ramText(self):
        return f"{self._snap.ram_used_gb:.1f} / {self._snap.ram_total_gb:.1f} GB"

    @Property(str, notify=updated)
    def diskLabel(self):
        return self._snap.disk_label

    @Property(float, notify=updated)
    def diskPercent(self):
        return self._snap.disk_percent

    @Property(str, notify=updated)
    def diskText(self):
        return f"{self._snap.disk_free_gb:.1f} / {self._snap.disk_total_gb:.0f} GB"

    @Property(bool, notify=updated)
    def hasBattery(self):
        return self._snap.has_battery

    @Property(float, notify=updated)
    def batteryPercent(self):
        return self._snap.battery_percent

    @Property(bool, notify=updated)
    def batteryPlugged(self):
        return self._snap.battery_plugged

    @Property(bool, notify=updated)
    def netConnected(self):
        return self._snap.net_connected

    @Property(str, notify=updated)
    def netDownText(self):
        return format_speed(self._snap.net_down_bps)

    @Property(str, notify=updated)
    def netUpText(self):
        return format_speed(self._snap.net_up_bps)
