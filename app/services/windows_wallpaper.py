"""Windows-এর ডেস্কটপ ওয়ালপেপার সেট করা।

দুটি পদ্ধতি (দুটোই Windows-এর অফিসিয়াল API, Administrator লাগে না):

1. IDesktopWallpaper (COM, Windows 8+) — প্রতিটি মনিটরে আলাদা ছবি এবং
   Fill/Fit/Stretch ইত্যাদি বসানোর ধরন নিয়ন্ত্রণ করা যায়।
2. SystemParametersInfoW(SPI_SETDESKWALLPAPER) — পুরনো কিন্তু খুব নির্ভরযোগ্য;
   প্রথমটি কোনো কারণে ব্যর্থ হলে এটি ব্যবহার হয় (সব মনিটরে একই ছবি)।

Windows System File কিছুই পরিবর্তন করা হয় না — শুধু বর্তমান ব্যবহারকারীর ওয়ালপেপার।
"""

import ctypes
import logging
import sys
from ctypes import POINTER, WINFUNCTYPE, byref, c_int, c_uint, c_void_p, c_wchar_p
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

# DESKTOP_WALLPAPER_POSITION
FIT_MODES = {"center": 0, "tile": 1, "stretch": 2, "fit": 3, "fill": 4, "span": 5}

_CLSID_DesktopWallpaper = "{C2CF3110-460E-4fc1-B9D0-8A1C0C9CC4BD}"
_IID_IDesktopWallpaper = "{B92B56A9-8B55-4E14-9A89-0199BBB6F93B}"
_CLSCTX_ALL = 0x17

# IDesktopWallpaper vtable-এ মেথডগুলোর ক্রম (IUnknown-এর ৩টি মেথডের পরে)
_RELEASE = 2
_SET_WALLPAPER = 3
_GET_WALLPAPER = 4
_GET_MONITOR_PATH_AT = 5
_GET_MONITOR_COUNT = 6
_GET_MONITOR_RECT = 7
_SET_POSITION = 10
_GET_POSITION = 11


@dataclass
class Monitor:
    device_id: str
    width: int
    height: int


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _RECT(ctypes.Structure):
    _fields_ = [("left", c_int), ("top", c_int), ("right", c_int), ("bottom", c_int)]


def _guid(text: str) -> _GUID:
    g = _GUID()
    ctypes.oledll.ole32.CLSIDFromString(c_wchar_p(text), byref(g))
    return g


class _DesktopWallpaper:
    """IDesktopWallpaper COM অবজেক্টের ছোট Python wrapper।"""

    def __init__(self):
        # COINIT_APARTMENTTHREADED; Qt আগেই চালু করে থাকলে ফলাফল উপেক্ষা করা নিরাপদ
        ctypes.windll.ole32.CoInitializeEx(None, 0x2)
        self._ptr = c_void_p()
        clsid, iid = _guid(_CLSID_DesktopWallpaper), _guid(_IID_IDesktopWallpaper)
        ctypes.oledll.ole32.CoCreateInstance(
            byref(clsid), None, _CLSCTX_ALL, byref(iid), byref(self._ptr)
        )
        self._vtbl = ctypes.cast(self._ptr, POINTER(POINTER(c_void_p))).contents

    def _call(self, index: int, *argtypes):
        # restype HRESULT হলে ব্যর্থতায় ctypes নিজেই OSError তোলে
        return WINFUNCTYPE(ctypes.HRESULT, c_void_p, *argtypes)(self._vtbl[index])

    def release(self) -> None:
        if self._ptr:
            WINFUNCTYPE(ctypes.c_ulong, c_void_p)(self._vtbl[_RELEASE])(self._ptr)
            self._ptr = c_void_p()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()

    @staticmethod
    def _take_string(p: c_void_p) -> str:
        if not p.value:
            return ""
        text = ctypes.wstring_at(p.value)
        ctypes.windll.ole32.CoTaskMemFree(p)
        return text

    def monitors(self) -> list[Monitor]:
        count = c_uint(0)
        self._call(_GET_MONITOR_COUNT, POINTER(c_uint))(self._ptr, byref(count))
        result = []
        for i in range(count.value):
            p = c_void_p()
            self._call(_GET_MONITOR_PATH_AT, c_uint, POINTER(c_void_p))(self._ptr, i, byref(p))
            device_id = self._take_string(p)
            rect = _RECT()
            try:
                self._call(_GET_MONITOR_RECT, c_wchar_p, POINTER(_RECT))(self._ptr, device_id, byref(rect))
            except OSError:
                continue  # সংযুক্ত নেই এমন মনিটর
            w, h = rect.right - rect.left, rect.bottom - rect.top
            if w > 0 and h > 0:
                result.append(Monitor(device_id, w, h))
        return result

    def set_wallpaper(self, monitor_id: str | None, path: str) -> None:
        self._call(_SET_WALLPAPER, c_wchar_p, c_wchar_p)(self._ptr, monitor_id, path)

    def get_wallpaper(self, monitor_id: str | None) -> str:
        p = c_void_p()
        self._call(_GET_WALLPAPER, c_wchar_p, POINTER(c_void_p))(self._ptr, monitor_id, byref(p))
        return self._take_string(p)

    def set_position(self, position: int) -> None:
        self._call(_SET_POSITION, c_int)(self._ptr, position)

    def get_position(self) -> int:
        pos = c_int(FIT_MODES["fill"])
        self._call(_GET_POSITION, POINTER(c_int))(self._ptr, byref(pos))
        return pos.value


# ---------------- পাবলিক ফাংশন ----------------

def list_monitors() -> list[Monitor]:
    """সংযুক্ত মনিটরের তালিকা (ক্রম = Windows-এর ক্রম)। ব্যর্থ হলে খালি তালিকা।"""
    if sys.platform != "win32":
        return []
    try:
        with _DesktopWallpaper() as dw:
            return dw.monitors()
    except OSError as exc:
        log.warning("মনিটরের তালিকা পাওয়া যায়নি: %s", exc)
        return []


def _apply_spi(path: str) -> bool:
    SPI_SETDESKWALLPAPER = 0x0014
    SPIF_UPDATEINIFILE_SENDCHANGE = 0x01 | 0x02
    ok = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, c_wchar_p(path), SPIF_UPDATEINIFILE_SENDCHANGE
    )
    return bool(ok)


def apply_wallpaper(path: Path | str, fit: str = "fill", monitor_id: str | None = None) -> bool:
    """ওয়ালপেপার সেট করে। monitor_id=None হলে সব মনিটরে।
    সফল হলে True, ব্যর্থ হলে False (কারণ লগে লেখা থাকে)।"""
    if sys.platform != "win32":
        log.error("ওয়ালপেপার সেট করা শুধু Windows-এ সমর্থিত")
        return False
    path = str(Path(path).resolve())
    if not Path(path).is_file():
        log.error("ওয়ালপেপার ফাইল নেই: %s", path)
        return False
    try:
        with _DesktopWallpaper() as dw:
            dw.set_position(FIT_MODES.get(fit, FIT_MODES["fill"]))
            dw.set_wallpaper(monitor_id, path)
        return True
    except OSError as exc:
        log.warning("IDesktopWallpaper ব্যর্থ (%s) — বিকল্প পদ্ধতি চেষ্টা হচ্ছে", exc)
    if monitor_id is not None:
        return False  # বিকল্প পদ্ধতিতে আলাদা মনিটর নির্বাচন সম্ভব নয়
    ok = _apply_spi(path)
    if not ok:
        log.error("SystemParametersInfoW-ও ব্যর্থ: %s", ctypes.WinError())
    return ok


def current_wallpaper(monitor_id: str | None = None) -> str:
    try:
        with _DesktopWallpaper() as dw:
            return dw.get_wallpaper(monitor_id)
    except OSError:
        return ""


def apply_fit(fit: str) -> bool:
    """বর্তমান ওয়ালপেপার না বদলে শুধু বসানোর ধরন (Fill/Fit…) বদলায়।"""
    try:
        with _DesktopWallpaper() as dw:
            dw.set_position(FIT_MODES.get(fit, FIT_MODES["fill"]))
        return True
    except OSError as exc:
        log.warning("Fit পরিবর্তন ব্যর্থ: %s", exc)
        return False


def current_fit() -> str:
    try:
        with _DesktopWallpaper() as dw:
            pos = dw.get_position()
    except OSError:
        return "fill"
    return next((name for name, v in FIT_MODES.items() if v == pos), "fill")
