"""Windows-এর বর্তমান ডেস্কটপ ওয়ালপেপারের পাথ পড়া (শুধু পড়া, কিছু বদলানো হয় না)।

Windows API: SystemParametersInfoW(SPI_GETDESKWALLPAPER)
Slideshow বা Spotlight চালু থাকলে অনেক সময় পাথ খালি আসে, তখন Windows যে
কপি রাখে (TranscodedWallpaper) সেটি ব্যবহার করা হয়।
"""

import ctypes
import os
import sys
from pathlib import Path

SPI_GETDESKWALLPAPER = 0x0073
MAX_PATH = 260


def _from_windows_api() -> Path | None:
    if sys.platform != "win32":
        return None
    buf = ctypes.create_unicode_buffer(MAX_PATH)
    ok = ctypes.windll.user32.SystemParametersInfoW(SPI_GETDESKWALLPAPER, MAX_PATH, buf, 0)
    if ok and buf.value:
        p = Path(buf.value)
        if p.is_file():
            return p
    return None


def _from_transcoded_copy() -> Path | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    p = Path(appdata) / "Microsoft" / "Windows" / "Themes" / "TranscodedWallpaper"
    return p if p.is_file() else None


def current_wallpaper_path() -> Path | None:
    return _from_windows_api() or _from_transcoded_copy()


def wallpaper_signature() -> tuple[str, float] | None:
    """পাথ ও শেষ পরিবর্তনের সময় — এটি বদলালে বুঝব ওয়ালপেপার বদলেছে।"""
    p = current_wallpaper_path()
    if p is None:
        return None
    try:
        return (str(p), p.stat().st_mtime)
    except OSError:
        return None
