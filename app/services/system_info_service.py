"""CPU, RAM, ডিস্ক, ব্যাটারি ও নেটওয়ার্কের তথ্য সংগ্রহ (psutil দিয়ে)।

এখানে কোনো UI কোড নেই — শুধু তথ্য। SystemMonitor controller এটি প্রতি
২ সেকেন্ডে ডেকে QML-এ পাঠায়।
"""

import os
import socket
import time
from dataclasses import dataclass

import psutil


@dataclass
class SystemSnapshot:
    cpu_percent: float = 0.0
    cpu_cores: int = 0
    ram_percent: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    disk_label: str = "C:"
    disk_percent: float = 0.0
    disk_free_gb: float = 0.0
    disk_total_gb: float = 0.0
    has_battery: bool = False
    battery_percent: float = 0.0
    battery_plugged: bool = False
    net_connected: bool = False
    net_down_bps: float = 0.0   # bytes per second
    net_up_bps: float = 0.0


GB = 1024 ** 3


def system_drive() -> str:
    """Windows যে ড্রাইভে ইনস্টল আছে (সাধারণত C:)।"""
    return os.environ.get("SystemDrive", "C:")


def format_speed(bytes_per_sec: float) -> str:
    units = ["B/s", "KB/s", "MB/s", "GB/s"]
    value = float(bytes_per_sec)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.0f} {unit}" if unit == "B/s" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB/s"


def _is_network_connected() -> bool:
    """Loopback ছাড়া কোনো চালু ইন্টারফেসে বৈধ IPv4 ঠিকানা আছে কি না।
    (ইন্টারনেটে কোনো রিকোয়েস্ট পাঠানো হয় না — গোপনীয়তা রক্ষা।)"""
    try:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()
    except OSError:
        return False
    for name, st in stats.items():
        if not st.isup or "loopback" in name.lower():
            continue
        for addr in addrs.get(name, []):
            if addr.family == socket.AF_INET:
                ip = addr.address
                if not ip.startswith("127.") and not ip.startswith("169.254."):
                    return True
    return False


class SystemInfoService:
    def __init__(self):
        self._last_net = psutil.net_io_counters()
        self._last_time = time.monotonic()
        psutil.cpu_percent(interval=None)  # প্রথম কল সবসময় 0 দেয়, তাই আগে একবার ডেকে রাখা

    def snapshot(self) -> SystemSnapshot:
        snap = SystemSnapshot()

        snap.cpu_percent = psutil.cpu_percent(interval=None)
        snap.cpu_cores = psutil.cpu_count(logical=True) or 0

        mem = psutil.virtual_memory()
        snap.ram_percent = mem.percent
        snap.ram_used_gb = (mem.total - mem.available) / GB
        snap.ram_total_gb = mem.total / GB

        drive = system_drive()
        snap.disk_label = drive
        try:
            du = psutil.disk_usage(drive + "\\")
            snap.disk_percent = du.percent
            snap.disk_free_gb = du.free / GB
            snap.disk_total_gb = du.total / GB
        except OSError:
            pass

        try:
            bat = psutil.sensors_battery()
        except (OSError, RuntimeError):
            bat = None
        if bat is not None:
            snap.has_battery = True
            snap.battery_percent = float(bat.percent)
            snap.battery_plugged = bool(bat.power_plugged)

        snap.net_connected = _is_network_connected()
        now = time.monotonic()
        try:
            net = psutil.net_io_counters()
            elapsed = max(now - self._last_time, 0.001)
            snap.net_down_bps = max(net.bytes_recv - self._last_net.bytes_recv, 0) / elapsed
            snap.net_up_bps = max(net.bytes_sent - self._last_net.bytes_sent, 0) / elapsed
            self._last_net = net
        except OSError:
            pass
        self._last_time = now

        return snap
