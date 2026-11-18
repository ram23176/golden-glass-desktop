"""কম্পিউটারের সব ড্রাইভ শনাক্ত করা ও স্টোরেজের তথ্য।

- ড্রাইভের তালিকা: GetLogicalDriveStringsW (USB লাগালে/খুললে নিজে থেকে বদলায়)
- নাম ও File System: GetVolumeInformationW
- ধরন (SSD / HDD / USB / নেটওয়ার্ক / CD): GetDriveTypeW + IOCTL_STORAGE_QUERY_PROPERTY
  (Administrator ছাড়াই শুধু পড়া যায় এমন তথ্য)
- জায়গা: psutil.disk_usage

এখানে কোনো UI নেই, এবং কিছুই লেখা/পরিবর্তন করা হয় না।
"""

import ctypes
import logging
import os
import struct
import sys
from dataclasses import asdict, dataclass

import psutil

log = logging.getLogger(__name__)
IS_WINDOWS = sys.platform == "win32"

# ফাঁকা জায়গা অনুযায়ী অবস্থা (মূল নির্দেশনার টেবিল অনুযায়ী)
BANDS = ("good", "warn", "low", "critical")
DEFAULT_BAND_COLORS = {"good": "#22C55E", "warn": "#FACC15", "low": "#FF8C00", "critical": "#EF4444"}


def band_for(free_percent: float) -> str:
    if free_percent >= 50:
        return "good"
    if free_percent >= 20:
        return "warn"
    if free_percent >= 10:
        return "low"
    return "critical"


def format_bytes(n: float) -> str:
    """Windows Explorer-এর মতো ১০২৪-ভিত্তিক হিসাব।"""
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    value = float(n)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit in ("B", "KB"):
                return f"{value:.0f} {unit}"
            return f"{value:.1f} {unit}" if value < 100 else f"{value:.0f} {unit}"
        value /= 1024
    return f"{value:.1f} PB"


@dataclass
class DriveInfo:
    letter: str               # "C"
    root: str                 # "C:\\"
    label: str                # ভলিউমের নাম (যেমন "OS"), না থাকলে ""
    fs: str                   # NTFS, FAT32, exFAT …
    drive_type: str           # fixed | removable | network | cdrom | ram | unknown
    kind: str                 # ssd | hdd | usb | removable | network | cdrom | ram | fixed
    bus: str                  # nvme | sata | usb | sd | …
    model: str
    ready: bool               # CD/কার্ড রিডারে মিডিয়া না থাকলে False
    is_system: bool
    total: int = 0
    used: int = 0
    free: int = 0

    @property
    def used_percent(self) -> float:
        return 100.0 * self.used / self.total if self.total else 0.0

    @property
    def free_percent(self) -> float:
        return 100.0 * self.free / self.total if self.total else 0.0

    @property
    def band(self) -> str:
        return band_for(self.free_percent)

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(used_percent=self.used_percent, free_percent=self.free_percent, band=self.band)
        return d


_DRIVE_TYPES = {2: "removable", 3: "fixed", 4: "network", 5: "cdrom", 6: "ram"}
_BUS_TYPES = {1: "scsi", 3: "ata", 7: "usb", 8: "raid", 10: "sas", 11: "sata", 12: "sd", 13: "mmc",
              14: "virtual", 15: "virtual", 17: "nvme", 18: "scm", 19: "ufs"}

# হার্ডওয়্যারের তথ্য বারবার পড়ার দরকার নেই — (অক্ষর, ভলিউম সিরিয়াল) অনুযায়ী মনে রাখা
_hw_cache: dict[tuple[str, int], tuple[str, str, bool | None]] = {}


def _volume_info(root: str) -> tuple[bool, str, str, int]:
    k32 = ctypes.windll.kernel32
    name = ctypes.create_unicode_buffer(261)
    fs = ctypes.create_unicode_buffer(261)
    serial = ctypes.c_ulong(0)
    old_mode = k32.SetErrorMode(0x0001)   # মিডিয়া না থাকলে Windows-এর "ডিস্ক ঢোকান" ডায়ালগ যেন না আসে
    try:
        ok = bool(k32.GetVolumeInformationW(root, name, 261, ctypes.byref(serial), None, None, fs, 261))
    finally:
        k32.SetErrorMode(old_mode)
    return ok, name.value, fs.value, serial.value


def _storage_query(letter: str, property_id: int) -> bytes | None:
    k32 = ctypes.windll.kernel32
    create = k32.CreateFileW
    create.restype = ctypes.c_void_p
    create.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p,
                       ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
    k32.DeviceIoControl.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong,
                                    ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    # access = 0: শুধু ডিভাইসের তথ্য জানতে চাওয়া (Administrator লাগে না)
    handle = create(f"\\\\.\\{letter}:", 0, 0x3, None, 3, 0, None)
    if not handle or handle == ctypes.c_void_p(-1).value:
        return None
    try:
        query = struct.pack("<ii4x", property_id, 0)
        out = ctypes.create_string_buffer(1024)
        returned = ctypes.c_ulong(0)
        ok = k32.DeviceIoControl(handle, 0x2D1400, query, len(query), out, 1024, ctypes.byref(returned), None)
        return out.raw[: returned.value] if ok else None
    finally:
        k32.CloseHandle(handle)


def _hardware(letter: str, serial: int) -> tuple[str, str, bool | None]:
    key = (letter, serial)
    if key in _hw_cache:
        return _hw_cache[key]
    bus, model, seek_penalty = "", "", None
    raw = _storage_query(letter, 0)       # StorageDeviceProperty
    if raw and len(raw) >= 32:
        bus = _BUS_TYPES.get(struct.unpack_from("<I", raw, 28)[0], "")
        offset = struct.unpack_from("<I", raw, 16)[0]
        if 0 < offset < len(raw):
            end = raw.find(b"\0", offset)
            model = raw[offset:end if end > 0 else None].decode("ascii", errors="replace").strip()
    raw = _storage_query(letter, 7)       # StorageDeviceSeekPenaltyProperty
    if raw and len(raw) >= 9:
        seek_penalty = bool(raw[8])
    _hw_cache[key] = (bus, model, seek_penalty)
    return _hw_cache[key]


def _kind(drive_type: str, bus: str, seek_penalty: bool | None) -> str:
    if drive_type == "removable":
        return "usb" if bus == "usb" else "removable"
    if drive_type == "fixed":
        if bus == "usb":
            return "usb"                  # USB দিয়ে লাগানো বাইরের হার্ডডিস্ক/SSD
        if bus == "nvme" or seek_penalty is False:
            return "ssd"
        if seek_penalty is True:
            return "hdd"
        return "fixed"
    return drive_type


def list_drives() -> list[DriveInfo]:
    if not IS_WINDOWS:
        return _list_drives_portable()
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetLogicalDriveStringsW(len(buf), buf)
    roots = [r for r in buf[:].split("\x00") if r]
    system = os.environ.get("SystemDrive", "C:").upper()[:1]

    drives = []
    for root in roots:
        letter = root[0].upper()
        drive_type = _DRIVE_TYPES.get(ctypes.windll.kernel32.GetDriveTypeW(root), "unknown")
        ready, label, fs, serial = _volume_info(root)
        bus, model, seek = ("", "", None)
        if drive_type in ("fixed", "removable") and ready:
            try:
                bus, model, seek = _hardware(letter, serial)
            except OSError:
                pass
        info = DriveInfo(letter, root, label, fs, drive_type, _kind(drive_type, bus, seek),
                         bus, model, ready, letter == system)
        if ready:
            try:
                usage = psutil.disk_usage(root)
                info.total, info.used, info.free = usage.total, usage.used, usage.free
            except OSError:
                info.ready = False
        drives.append(info)
    return drives


def _list_drives_portable() -> list[DriveInfo]:
    """Windows ছাড়া অন্য সিস্টেমে (শুধু টেস্টের জন্য) psutil দিয়ে।"""
    result = []
    for p in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(p.mountpoint)
        except OSError:
            continue
        letter = (p.mountpoint.strip("/") or "/")[:1].upper()
        result.append(DriveInfo(letter, p.mountpoint, "", p.fstype, "fixed", "fixed", "", "", True,
                                p.mountpoint == "/", u.total, u.used, u.free))
    return result
