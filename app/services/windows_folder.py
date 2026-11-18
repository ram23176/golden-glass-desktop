"""Windows ফোল্ডার আইকনের নিম্নস্তরের কাজ (শুধু Windows-এর অফিসিয়াল API)।

- SHGetSetFolderCustomSettings: ফোল্ডারের desktop.ini-তে আইকন লেখা/পড়া/মোছা।
  এটি নিজেই desktop.ini-কে hidden+system করে, ফোল্ডারে প্রয়োজনীয় attribute দেয়
  এবং Explorer-কে জানায়। desktop.ini-র অন্য লাইন (যেমন Documents ফোল্ডারের নাম) অক্ষত থাকে।
- IShellItemImageFactory: Explorer এখন আসলে কোন আইকন দেখাচ্ছে তার ছবি (প্রিভিউ ও যাচাই)।

কোনো System DLL বা Windows ফাইল পরিবর্তন করা হয় না।
"""

import ctypes
import logging
import os
import sys
from ctypes import POINTER, WINFUNCTYPE, byref, c_void_p, wintypes
from pathlib import Path

from PySide6.QtGui import QImage

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"

FILE_ATTRIBUTE_READONLY = 0x01
FILE_ATTRIBUTE_HIDDEN = 0x02
FILE_ATTRIBUTE_SYSTEM = 0x04
FILE_ATTRIBUTE_DIRECTORY = 0x10
FILE_ATTRIBUTE_NORMAL = 0x80
INVALID_ATTRIBUTES = 0xFFFFFFFF

FCSM_ICONFILE = 0x10
FCS_READ = 0x1
FCS_FORCEWRITE = 0x2


class _FolderCustomSettings(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("dwMask", wintypes.DWORD),
        ("pvid", c_void_p),
        ("pszWebViewTemplate", wintypes.LPWSTR),
        ("cchWebViewTemplate", wintypes.DWORD),
        ("pszWebViewTemplateVersion", wintypes.LPWSTR),
        ("pszInfoTip", wintypes.LPWSTR),
        ("cchInfoTip", wintypes.DWORD),
        ("pclsid", c_void_p),
        ("dwFlags", wintypes.DWORD),
        ("pszIconFile", wintypes.LPWSTR),
        ("cchIconFile", wintypes.DWORD),
        ("iIconIndex", ctypes.c_int),
        ("pszLogo", wintypes.LPWSTR),
        ("cchLogo", wintypes.DWORD),
    ]


def _fcs_api():
    fn = ctypes.windll.shell32.SHGetSetFolderCustomSettings
    fn.argtypes = [POINTER(_FolderCustomSettings), wintypes.LPCWSTR, wintypes.DWORD]
    fn.restype = ctypes.c_long
    return fn


# ---------------- আইকন পড়া / লেখা ----------------

def read_folder_icon(folder: Path) -> tuple[str | None, int]:
    """desktop.ini-তে বর্তমান আইকন (না থাকলে None)।"""
    if not IS_WINDOWS:
        return None, 0
    buf = ctypes.create_unicode_buffer(1024)
    s = _FolderCustomSettings()
    s.dwSize = ctypes.sizeof(s)
    s.dwMask = FCSM_ICONFILE
    s.pszIconFile = ctypes.cast(buf, wintypes.LPWSTR)
    s.cchIconFile = len(buf)
    hr = _fcs_api()(byref(s), str(folder), FCS_READ)
    if hr < 0 or not buf.value:
        return None, 0
    return buf.value, s.iIconIndex


def write_folder_icon(folder: Path, icon: str | None, index: int = 0) -> None:
    """icon=None দিলে কাস্টম আইকন মুছে ফেলে। ব্যর্থ হলে OSError।"""
    if not IS_WINDOWS:
        raise OSError("শুধু Windows-এ সমর্থিত")
    s = _FolderCustomSettings()
    s.dwSize = ctypes.sizeof(s)
    s.dwMask = FCSM_ICONFILE
    s.pszIconFile = icon
    s.cchIconFile = 0
    s.iIconIndex = index
    hr = _fcs_api()(byref(s), str(folder), FCS_FORCEWRITE)
    if hr < 0:
        raise OSError(f"SHGetSetFolderCustomSettings ব্যর্থ (HRESULT 0x{hr & 0xFFFFFFFF:08X})")


# ---------------- Attribute ----------------

def get_attributes(path: Path) -> int:
    if not IS_WINDOWS:
        return 0
    attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
    return 0 if attrs == INVALID_ATTRIBUTES else attrs


def set_attributes(path: Path, attrs: int) -> bool:
    if not IS_WINDOWS:
        return False
    return bool(ctypes.windll.kernel32.SetFileAttributesW(str(path), attrs))


def hide_file(path: Path) -> None:
    set_attributes(path, FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)


def delete_file(path: Path) -> None:
    """hidden/system/read-only হলেও নিরাপদে মোছা।"""
    path = Path(path)
    if path.exists():
        set_attributes(path, FILE_ATTRIBUTE_NORMAL)
        path.unlink()


def restore_folder_attributes(folder: Path, original: int) -> None:
    """আমরা যোগ করা READONLY/SYSTEM attribute সরিয়ে আগের অবস্থায় ফেরানো।"""
    current = get_attributes(folder)
    if not current:
        return
    keep = current & ~(FILE_ATTRIBUTE_READONLY | FILE_ATTRIBUTE_SYSTEM)
    keep |= original & (FILE_ATTRIBUTE_READONLY | FILE_ATTRIBUTE_SYSTEM)
    if keep != current:
        set_attributes(folder, keep & ~FILE_ATTRIBUTE_DIRECTORY or FILE_ATTRIBUTE_NORMAL)


# ---------------- Explorer-কে জানানো ----------------

SHCNE_UPDATEDIR = 0x00001000
SHCNE_UPDATEITEM = 0x00002000
SHCNF_PATHW = 0x0005
SHCNF_FLUSHNOWAIT = 0x3000


def notify_shell(folder: Path) -> None:
    if not IS_WINDOWS:
        return
    notify = ctypes.windll.shell32.SHChangeNotify
    notify.argtypes = [ctypes.c_long, wintypes.UINT, wintypes.LPCWSTR, wintypes.LPCWSTR]
    notify(SHCNE_UPDATEITEM, SHCNF_PATHW | SHCNF_FLUSHNOWAIT, str(folder), None)
    notify(SHCNE_UPDATEDIR, SHCNF_PATHW | SHCNF_FLUSHNOWAIT, str(Path(folder).parent), None)


# ---------------- কোন ফোল্ডার বদলানো যাবে না ----------------

def _is_within(path: Path, parent: str | None) -> bool:
    if not parent:
        return False
    try:
        return os.path.commonpath([os.path.normcase(str(path)), os.path.normcase(parent)]) == os.path.normcase(parent)
    except ValueError:  # ভিন্ন ড্রাইভ
        return False


def blocked_reason(folder: Path) -> str | None:
    """নিরাপত্তার জন্য যেসব ফোল্ডারে হাত দেওয়া হবে না। ফেরত দেয় i18n key বা None।"""
    folder = Path(folder)
    if not folder.is_dir():
        return "fc_err_not_folder"
    resolved = folder.resolve()
    if resolved.parent == resolved:                      # C:\  D:\ ইত্যাদি
        return "fc_err_drive_root"
    for env in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData"):
        if _is_within(resolved, os.environ.get(env)):
            return "fc_err_system"
    return None


# ---------------- Explorer-এর আসল আইকনের ছবি ----------------

class _GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class _BITMAP(ctypes.Structure):
    _fields_ = [("bmType", ctypes.c_long), ("bmWidth", ctypes.c_long), ("bmHeight", ctypes.c_long),
                ("bmWidthBytes", ctypes.c_long), ("bmPlanes", wintypes.WORD),
                ("bmBitsPixel", wintypes.WORD), ("bmBits", c_void_p)]


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def _hbitmap_to_qimage(hbitmap: int) -> QImage:
    """HBITMAP → QImage, উপর থেকে নিচে সারি এবং alpha (স্বচ্ছতা) সহ।"""
    gdi32, user32 = ctypes.windll.gdi32, ctypes.windll.user32
    gdi32.GetObjectW.argtypes = [c_void_p, ctypes.c_int, c_void_p]
    gdi32.GetDIBits.argtypes = [c_void_p, c_void_p, wintypes.UINT, wintypes.UINT, c_void_p, c_void_p, wintypes.UINT]
    user32.GetDC.restype = c_void_p
    user32.ReleaseDC.argtypes = [c_void_p, c_void_p]

    bm = _BITMAP()
    if not gdi32.GetObjectW(hbitmap, ctypes.sizeof(bm), byref(bm)):
        return QImage()
    w, h = bm.bmWidth, abs(bm.bmHeight)
    header = _BITMAPINFOHEADER(ctypes.sizeof(_BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buffer = (ctypes.c_ubyte * (w * h * 4))()
    hdc = user32.GetDC(None)
    try:
        lines = gdi32.GetDIBits(hdc, hbitmap, 0, h, buffer, byref(header), 0)
    finally:
        user32.ReleaseDC(None, hdc)
    if lines != h:
        return QImage()
    data = bytes(buffer)
    has_alpha = any(data[3::4])
    fmt = QImage.Format.Format_ARGB32_Premultiplied if has_alpha else QImage.Format.Format_RGB32
    return QImage(data, w, h, w * 4, fmt).copy()


_IID_IShellItemImageFactory = "{bcc18b79-ba16-442f-80c4-8a59c30c463b}"
SIIGBF_ICONONLY = 0x4


def shell_icon_image(path: Path, size: int) -> QImage:
    """Explorer যে আইকন দেখায় হুবহু সেটি (ব্যর্থ হলে খালি QImage)।"""
    if not IS_WINDOWS:
        return QImage()
    ctypes.windll.ole32.CoInitializeEx(None, 0x2)   # থ্রেড প্রতি একবার; আগে হয়ে থাকলে নিরাপদে উপেক্ষিত
    iid = _GUID()
    ptr = c_void_p()
    try:
        ctypes.oledll.ole32.CLSIDFromString(_IID_IShellItemImageFactory, byref(iid))
        ctypes.oledll.shell32.SHCreateItemFromParsingName(str(path), None, byref(iid), byref(ptr))
    except OSError:
        return QImage()
    vtbl = ctypes.cast(ptr, POINTER(POINTER(c_void_p))).contents
    release = WINFUNCTYPE(ctypes.c_ulong, c_void_p)(vtbl[2])
    hbitmap = c_void_p()
    try:
        get_image = WINFUNCTYPE(ctypes.HRESULT, c_void_p, _SIZE, ctypes.c_int, POINTER(c_void_p))(vtbl[3])
        get_image(ptr, _SIZE(size, size), SIIGBF_ICONONLY, byref(hbitmap))
        return _hbitmap_to_qimage(hbitmap.value)
    except OSError:
        return QImage()
    finally:
        if hbitmap.value:
            ctypes.windll.gdi32.DeleteObject(hbitmap)
        release(ptr)
