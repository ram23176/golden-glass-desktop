"""app_settings টেবিলে সেটিংস পড়া ও লেখা।

মান JSON হিসেবে রাখা হয়, তাই bool / int / str / list — সব সঠিক টাইপে ফেরত আসে।
ডেটাবেসে কোনো মান না থাকলে DEFAULTS থেকে ডিফল্ট মান দেওয়া হয়।
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any

from app.database.connection import Database

log = logging.getLogger(__name__)

DEFAULTS: dict[str, Any] = {
    "language": "bn",
    "dark_mode": True,
    "animations_enabled": True,
    "performance_mode": False,
    "current_theme": "golden_glass",
    # Appearance (সব থিমে একসঙ্গে প্রযোজ্য)
    "appearance": {
        "cardOpacity": 0.60,          # কার্ডের অস্বচ্ছতা (০.৩০–০.৯৫)
        "radius": 16,                 # কোণার গোলাই (px)
        "glow": 1.0,                  # গ্লো-এর তীব্রতা (০–১.৫)
        "animSpeed": 1.0,             # অ্যানিমেশনের গতি (০.৫ ধীর – ২ দ্রুত)
        "blur": 48,                   # পটভূমির ব্লার (০–৬৪)
        "wallpaperBackground": True,  # পটভূমিতে বর্তমান ওয়ালপেপার
    },
    "minimize_to_tray": True,

    # ---- Startup, নোটিফিকেশন ও ব্যাকআপ (Phase 8) ----
    # Windows-এর সঙ্গে চালু হওয়া রেজিস্ট্রিতে থাকে (এখানে নয়) — সেটিই আসল অবস্থা
    "start_minimized": True,                # Windows-এর সঙ্গে চালু হলে শুধু Tray-তে
    "notifications_enabled": True,          # Windows নোটিফিকেশন (Tray বার্তা)
    "auto_backup_enabled": False,           # সাপ্তাহিক স্বয়ংক্রিয় ব্যাকআপ
    "last_auto_backup_at": None,

    # ---- Wallpaper Manager (Phase 3) ----
    # ব্যবহারকারীর অনুমতি ছাড়া ওয়ালপেপার বদলানো উচিত নয়, তাই অটো চেঞ্জার শুরুতে বন্ধ;
    # চালু করলে ডিফল্ট ব্যবধান ৫ মিনিট।
    "wallpaper_auto_enabled": False,
    "wallpaper_interval_minutes": 5,
    "wallpaper_order": "sequential",        # sequential | random
    "wallpaper_favorites_only": False,
    "wallpaper_rotation_category": "all",   # all | ক্যাটাগরির key
    "wallpaper_fit": "fill",                # fill | fit | stretch | center | span | tile
    "wallpaper_multi_monitor": "same",      # same | different
    "wallpaper_current_id": None,
    "wallpaper_last_changed_at": None,

    # ---- Folder Color (Phase 4) ----
    "folder_context_menu": False,           # Explorer-এর Right-click মেনু (ব্যবহারকারী চালু করবেন)

    # ---- Drive Monitor (Phase 5) ----
    # ফাঁকা জায়গা অনুযায়ী রং: ৫০–১০০% সবুজ, ২০–৪৯% হলুদ, ১০–১৯% কমলা, ০–৯% লাল
    "drive_band_colors": {"good": "#22C55E", "warn": "#FACC15", "low": "#FF8C00", "critical": "#EF4444"},
}


class SettingsService:
    def __init__(self, db: Database):
        self.db = db

    def get(self, key: str, default: Any = None) -> Any:
        row = self.db.fetchone("SELECT value FROM app_settings WHERE key = ?", (key,))
        if row is None:
            return DEFAULTS.get(key, default)
        try:
            return json.loads(row["value"])
        except (ValueError, TypeError):
            log.warning("সেটিং '%s'-এর মান নষ্ট, ডিফল্ট ব্যবহার হচ্ছে", key)
            return DEFAULTS.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.db.execute(
            """
            INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value,
                                           updated_at = excluded.updated_at
            """,
            (key, json.dumps(value), datetime.now(timezone.utc).isoformat()),
        )

    def has(self, key: str) -> bool:
        """ব্যবহারকারী (বা অ্যাপ) কখনো এই সেটিং সংরক্ষণ করেছে কি না।"""
        return self.db.fetchone("SELECT 1 FROM app_settings WHERE key = ?", (key,)) is not None

    def reset_all(self) -> None:
        self.db.execute("DELETE FROM app_settings")
