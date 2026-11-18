"""Windows 11-এর নিজস্ব (DWM) গোলাকার কোণা ও সোনালি বর্ডার।

এটি Windows-এর অফিসিয়াল API (DwmSetWindowAttribute) — শুধু আমাদের নিজের
উইন্ডোর চেহারা বদলায়, সিস্টেমের কিছু পরিবর্তন করে না।
Windows 10-এ এই API নেই; তখন চুপচাপ উপেক্ষা করা হয় (চৌকো কোণা থাকবে)।
"""

import ctypes
import logging
import sys

log = logging.getLogger(__name__)

DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWCP_ROUND = 2


def _rgb_to_colorref(hex_color: str) -> int:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b << 16) | (g << 8) | r      # Windows COLORREF = 0x00BBGGRR


def apply_window_style(hwnd: int, border_hex: str = "#E09A10") -> None:
    if sys.platform != "win32" or not hwnd:
        return
    try:
        dwm = ctypes.windll.dwmapi
        corner = ctypes.c_int(DWMWCP_ROUND)
        dwm.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), DWMWA_WINDOW_CORNER_PREFERENCE,
            ctypes.byref(corner), ctypes.sizeof(corner),
        )
        border = ctypes.c_uint(_rgb_to_colorref(border_hex))
        dwm.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), DWMWA_BORDER_COLOR,
            ctypes.byref(border), ctypes.sizeof(border),
        )
    except (AttributeError, OSError) as exc:
        log.info("DWM স্টাইল প্রয়োগ করা যায়নি (Windows 10 হলে স্বাভাবিক): %s", exc)
