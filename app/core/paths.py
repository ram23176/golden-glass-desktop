"""সব গুরুত্বপূর্ণ ফোল্ডার ও ফাইলের পাথ।

- RESOURCE_DIR: প্রোগ্রামের সঙ্গে আসা ফাইল (ui/, assets/)। PyInstaller দিয়ে
  EXE বানালে এগুলো sys._MEIPASS-এ থাকে, তাই দুই অবস্থাই সামলানো হয়েছে।
- USER_DATA_DIR: ব্যবহারকারীর ডেটা (ডেটাবেস, লগ)। Windows-এর নিয়ম অনুযায়ী
  %LOCALAPPDATA%\\GoldenGlassDesktop — এখানে লিখতে Administrator লাগে না।
"""

import os
import sys
from pathlib import Path

from app.core.app_info import APP_ID


def _resource_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def _user_data_dir() -> Path:
    # টেস্টের সময় আলাদা ফোল্ডার ব্যবহারের সুযোগ
    override = os.environ.get("GOLDENGLASS_DATA_DIR")
    if override:
        return Path(override)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / APP_ID


RESOURCE_DIR = _resource_dir()
UI_DIR = RESOURCE_DIR / "ui"
ASSETS_DIR = RESOURCE_DIR / "assets"
MAIN_QML = UI_DIR / "qml" / "Main.qml"
APP_ICON = ASSETS_DIR / "images" / "logo.svg"

BUNDLED_WALLPAPER_DIR = ASSETS_DIR / "wallpapers"   # সফটওয়্যারের সঙ্গে আসা ছবি (শুধু পড়া)

USER_DATA_DIR = _user_data_dir()
# টেস্ট/bundle যাচাইয়ের আলাদা ডেটা ফোল্ডার — তখন অ্যাপ নিজে থেকে রেজিস্ট্রি (Right-click মেনু,
# স্টার্টআপ) নতুন করে লেখে না, নইলে আসল মেনু temp ফোল্ডার বা ভুল প্রোগ্রামের দিকে চলে যায়
SANDBOX = bool(os.environ.get("GOLDENGLASS_DATA_DIR"))
DATABASE_PATH = USER_DATA_DIR / "goldenglass.db"
LOG_DIR = USER_DATA_DIR / "logs"
USER_WALLPAPER_DIR = USER_DATA_DIR / "wallpapers"   # ব্যবহারকারীর যোগ করা ছবির কপি
THUMBNAIL_DIR = USER_DATA_DIR / "thumbnails"        # গ্যালারির ছোট প্রিভিউ (cache)
DRIVE_ICON_DIR = USER_DATA_DIR / "drive_icons"      # File Explorer-এর ড্রাইভ আইকন (.ico)


def ensure_user_dirs() -> None:
    """প্রথমবার চালালে প্রয়োজনীয় ফোল্ডার তৈরি করে।"""
    for d in (USER_DATA_DIR, LOG_DIR, USER_WALLPAPER_DIR, THUMBNAIL_DIR, DRIVE_ICON_DIR):
        d.mkdir(parents=True, exist_ok=True)
