"""RAM Cleaner — মেমোরি খালি করা ও অপ্রয়োজনীয় (junk) ফাইল মোছা।

মেমোরি:
  প্রতিটি চলমান প্রোগ্রামের অব্যবহৃত মেমোরি (working set) Windows-এর অফিসিয়াল
  EmptyWorkingSet API দিয়ে ছেড়ে দেওয়া। কোনো প্রোগ্রাম বন্ধ হয় না, কোনো ডেটা হারায় না;
  প্রোগ্রাম দরকার হলে আবার মেমোরি নেয়, তাই ফল সাময়িক। Administrator ছাড়া শুধু
  নিজের অ্যাকাউন্টের প্রোগ্রামগুলোতে কাজ করে — সেটাই যথেষ্ট ও নিরাপদ।

Junk ফাইল (শুধু বর্তমান ব্যবহারকারীর ফোল্ডার, Administrator লাগে না):
  temp           %TEMP% — ২৪ ঘণ্টার বেশি পুরনো ফাইল (এখন চলা প্রোগ্রামের ফাইল বাদ)
  recycle_bin    Recycle Bin (Windows API দিয়ে খালি)
  browser_cache  Chrome / Edge / Brave / Firefox-এর শুধু cache — পাসওয়ার্ড, history, cookie নয়
  error_reports  Windows Error Reporting ও crash dump
  shader_cache   DirectX / গ্রাফিক্স কার্ডের shader cache (দরকার হলে আবার তৈরি হয়)

নিরাপত্তা:
  • symlink/junction কখনো অনুসরণ বা মোছা হয় না (অন্য ফোল্ডারের ফাইল যেন না মোছে)
  • প্রতিটি ফাইল ক্যাটাগরির মূল ফোল্ডারের ভেতরে কি না যাচাই করে তবেই মোছা
  • ব্যবহারে থাকা ফাইল মোছা না গেলে চুপচাপ বাদ — কোনো প্রোগ্রাম বন্ধ করা হয় না
"""

import ctypes
import logging
import os
import stat
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import psutil

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"

CATEGORIES = ("temp", "recycle_bin", "browser_cache", "error_reports", "shader_cache")
TEMP_MIN_AGE_S = 24 * 3600
FILE_ATTRIBUTE_REPARSE_POINT = 0x400


@dataclass
class ScanResult:
    files: int = 0
    size: int = 0


@dataclass
class CleanResult:
    files: int = 0
    freed: int = 0
    skipped: int = 0


# ======================= মেমোরি =======================

def memory_status() -> dict:
    vm = psutil.virtual_memory()
    return {"total": vm.total, "available": vm.available, "used": vm.total - vm.available,
            "percent": vm.percent}


PROCESS_SET_QUOTA = 0x0100
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def trim_memory(settle_s: float = 0.6) -> tuple[int, int]:
    """সব প্রোগ্রামের অব্যবহৃত মেমোরি ছেড়ে দেয়। ফেরত: (কতগুলো প্রোগ্রাম, কত বাইট খালি হলো)।"""
    if not IS_WINDOWS:
        return 0, 0
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.K32EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    k32.K32EmptyWorkingSet.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]

    before = psutil.virtual_memory().available
    own = os.getpid()
    trimmed = 0
    for pid in psutil.pids():
        if pid in (0, 4, own):          # System Idle, System ও নিজে (নিজেরটা ছাঁটলে UI ঝাঁকুনি দেয়)
            continue
        handle = k32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            continue                    # অন্য ব্যবহারকারী/সিস্টেমের প্রোগ্রাম — অনুমতি নেই
        try:
            if k32.K32EmptyWorkingSet(handle):
                trimmed += 1
        finally:
            k32.CloseHandle(handle)
    time.sleep(settle_s)                # Windows-কে পেজগুলো তালিকায় সরানোর সময় দেওয়া
    after = psutil.virtual_memory().available
    freed = max(0, after - before)
    log.info("RAM পরিষ্কার: %d প্রোগ্রাম, %.0f MB খালি", trimmed, freed / 1024 ** 2)
    return trimmed, freed


# ======================= Junk ফাইলের ফোল্ডার =======================

def _local_appdata() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")


def _browser_cache_dirs(local: Path) -> list[Path]:
    dirs: list[Path] = []
    chromium = [local / "Google" / "Chrome" / "User Data",
                local / "Microsoft" / "Edge" / "User Data",
                local / "BraveSoftware" / "Brave-Browser" / "User Data"]
    for root in chromium:
        try:
            profiles = [p for p in root.iterdir() if p.is_dir()]
        except OSError:
            continue
        for profile in profiles:
            if not (profile / "Preferences").is_file():      # শুধু আসল প্রোফাইল ফোল্ডার
                continue
            dirs += [profile / "Cache", profile / "Code Cache", profile / "GPUCache"]
    try:
        dirs += [p / "cache2" for p in (local / "Mozilla" / "Firefox" / "Profiles").iterdir() if p.is_dir()]
    except OSError:
        pass
    return dirs


def category_roots(key: str) -> list[Path]:
    """ক্যাটাগরির ফোল্ডারগুলো (যেগুলো এখন আছে)। recycle_bin-এর কোনো ফোল্ডার নেই — API দিয়ে।"""
    local = _local_appdata()
    if key == "temp":
        roots = [Path(tempfile.gettempdir())]
    elif key == "browser_cache":
        roots = _browser_cache_dirs(local)
    elif key == "error_reports":
        wer = local / "Microsoft" / "Windows" / "WER"
        roots = [wer / "ReportArchive", wer / "ReportQueue", local / "CrashDumps"]
    elif key == "shader_cache":
        roots = [local / "D3DSCache", local / "NVIDIA" / "DXCache", local / "NVIDIA" / "GLCache",
                 local / "AMD" / "DxCache", local / "AMD" / "DxcCache"]
    else:
        roots = []
    return [r for r in roots if r.is_dir() and not _is_link(r)]


def min_age(key: str) -> float:
    return TEMP_MIN_AGE_S if key == "temp" else 0.0


# ======================= ফাইল খোঁজা ও মোছা =======================

def _is_link(path: Path | os.DirEntry) -> bool:
    try:
        st = os.stat(path, follow_symlinks=False) if not isinstance(path, os.DirEntry) \
            else path.stat(follow_symlinks=False)
    except OSError:
        return True                     # পড়া না গেলে নিরাপদ পথ: এড়িয়ে যাওয়া
    attrs = st.st_file_attributes if IS_WINDOWS else 0
    return stat.S_ISLNK(st.st_mode) or bool(attrs & FILE_ATTRIBUTE_REPARSE_POINT)


def _walk(root: Path, age_s: float, now: float):
    """(ফোল্ডার?, পাথ, আকার) — নিচের স্তর আগে, link কখনো নয়।"""
    try:
        entries = list(os.scandir(root))
    except OSError:
        return
    for e in entries:
        if _is_link(e):
            continue
        try:
            is_dir = e.is_dir(follow_symlinks=False)
            st = e.stat(follow_symlinks=False)
        except OSError:
            continue
        if is_dir:
            yield from _walk(Path(e.path), age_s, now)
            if not age_s or now - st.st_mtime >= age_s:
                yield True, e.path, 0
        elif not age_s or now - st.st_mtime >= age_s:
            yield False, e.path, st.st_size


def _inside(path: str, root: Path) -> bool:
    try:
        return os.path.commonpath([os.path.normcase(path), os.path.normcase(str(root))]) == \
            os.path.normcase(str(root))
    except ValueError:
        return False


def _scan_dirs(roots: list[Path], age_s: float) -> ScanResult:
    result = ScanResult()
    now = time.time()
    for root in roots:
        for is_dir, _path, size in _walk(root, age_s, now):
            if not is_dir:
                result.files += 1
                result.size += size
    return result


def _clean_dirs(roots: list[Path], age_s: float) -> CleanResult:
    result = CleanResult()
    now = time.time()
    for root in roots:
        for is_dir, path, size in _walk(root, age_s, now):
            if not _inside(path, root) or os.path.normcase(path) == os.path.normcase(str(root)):
                continue
            try:
                if is_dir:
                    os.rmdir(path)              # শুধু খালি ফোল্ডার; ভরা থাকলে OSError → থাকে
                    continue
                try:
                    os.remove(path)
                except PermissionError:
                    os.chmod(path, stat.S_IWRITE)   # read-only ফাইল
                    os.remove(path)
                result.files += 1
                result.freed += size
            except OSError:
                if not is_dir:
                    result.skipped += 1         # খোলা প্রোগ্রাম ব্যবহার করছে
    return result


# ======================= Recycle Bin =======================

class _SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


SHERB_NOCONFIRMATION = 0x1
SHERB_NOPROGRESSUI = 0x2
SHERB_NOSOUND = 0x4


def _recycle_bin_scan() -> ScanResult:
    if not IS_WINDOWS:
        return ScanResult()
    info = _SHQUERYRBINFO()
    info.cbSize = ctypes.sizeof(info)
    hr = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
    if hr != 0:
        return ScanResult()
    return ScanResult(files=int(info.i64NumItems), size=int(info.i64Size))


def _recycle_bin_clean() -> CleanResult:
    before = _recycle_bin_scan()
    if not IS_WINDOWS or before.files == 0:
        return CleanResult()
    fn = ctypes.windll.shell32.SHEmptyRecycleBinW
    fn.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint]
    fn.restype = ctypes.c_long
    fn(None, None, SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND)
    after = _recycle_bin_scan()
    return CleanResult(files=max(0, before.files - after.files), freed=max(0, before.size - after.size),
                       skipped=after.files)


# ======================= বাইরের জন্য =======================

def scan(key: str) -> ScanResult:
    if key == "recycle_bin":
        return _recycle_bin_scan()
    return _scan_dirs(category_roots(key), min_age(key))


def clean(key: str) -> CleanResult:
    if key == "recycle_bin":
        result = _recycle_bin_clean()
    else:
        result = _clean_dirs(category_roots(key), min_age(key))
    log.info("পরিষ্কার (%s): %d ফাইল, %.1f MB, %d বাদ", key, result.files, result.freed / 1024 ** 2, result.skipped)
    return result
