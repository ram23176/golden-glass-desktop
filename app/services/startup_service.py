"""Windows চালু হলে Golden Glass চালু হওয়া (Start with Windows)।

Windows-এর অফিসিয়াল per-user পদ্ধতি:
    HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run  →  "GoldenGlassDesktop"
Administrator লাগে না। Task Manager → Startup apps-এও এটি দেখা যায় এবং সেখান থেকেও বন্ধ করা যায়;
সেভাবে বন্ধ থাকলে Windows "StartupApproved" অংশে চিহ্ন রাখে — আমরা সেটিও পড়ি।
"""

import logging
import sys

from app.core import paths
from app.services.shell_integration import launcher_parts

log = logging.getLogger(__name__)

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
VALUE_NAME = "GoldenGlassDesktop"
IS_WINDOWS = sys.platform == "win32"


def command() -> str:
    return " ".join(f'"{p}"' for p in launcher_parts()) + " --startup"


def _read(key: str, name: str):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def status() -> str:
    """'on' | 'off' | 'disabled_by_user' (Task Manager / Windows Settings থেকে বন্ধ)।"""
    if not IS_WINDOWS or _read(RUN_KEY, VALUE_NAME) is None:
        return "off"
    approved = _read(APPROVED_KEY, VALUE_NAME)
    # প্রথম বাইট 0x02/0x06 = চালু, বিজোড় (0x03/0x07) = ব্যবহারকারী বন্ধ করেছেন
    if isinstance(approved, (bytes, bytearray)) and approved and approved[0] & 0x01:
        return "disabled_by_user"
    return "on"


def enable() -> None:
    """ব্যবহারকারী নিজে চালু করলে Task Manager-এর "বন্ধ" চিহ্নও সরানো হয়।"""
    if not IS_WINDOWS:
        raise OSError("শুধু Windows-এ সমর্থিত")
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
        winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, command())
    _delete(APPROVED_KEY, VALUE_NAME)
    log.info("Windows-এর সঙ্গে চালু: চালু করা হয়েছে")


def disable() -> None:
    if not IS_WINDOWS:
        return
    _delete(RUN_KEY, VALUE_NAME)
    _delete(APPROVED_KEY, VALUE_NAME)
    log.info("Windows-এর সঙ্গে চালু: বন্ধ করা হয়েছে")


def refresh_command() -> None:
    """অ্যাপের ফোল্ডার বদলালে (যেমন ইনস্টলের পরে) রেজিস্ট্রির কমান্ডও হালনাগাদ।"""
    if paths.SANDBOX:
        return
    if IS_WINDOWS and status() == "on" and _read(RUN_KEY, VALUE_NAME) != command():
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, command())


def _delete(key: str, name: str) -> None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, name)
    except OSError:
        pass
