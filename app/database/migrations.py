"""Database Migration System।

প্রতিটি Migration-এর একটি ভার্সন নম্বর থাকে। অ্যাপ চালু হলে যেগুলো এখনও
প্রয়োগ হয়নি শুধু সেগুলো চলে, এবং schema_migrations টেবিলে লেখা থাকে।
ফলে পরের Phase-এ নতুন টেবিল যোগ করলে পুরনো ব্যবহারকারীর ডেটা নষ্ট হয় না।

নিয়ম: পুরনো Migration কখনো বদলাবেন না — সবসময় নতুন ভার্সন যোগ করুন।
"""

import logging
from datetime import datetime, timezone

from app.database.connection import Database

log = logging.getLogger(__name__)

# (ভার্সন, নাম, SQL statement-এর তালিকা)
MIGRATIONS: list[tuple[int, str, list[str]]] = [
    (
        1,
        "create_app_settings",
        [
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key        TEXT PRIMARY KEY,
                value      TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
        ],
    ),
    (
        2,
        "create_wallpaper_tables",
        [
            # ক্যাটাগরির নাম ভাষা অনুযায়ী i18n.py থেকে আসে (cat_<key>)
            """
            CREATE TABLE IF NOT EXISTS wallpaper_categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                key         TEXT NOT NULL UNIQUE,
                group_name  TEXT NOT NULL DEFAULT 'other',
                sort_order  INTEGER NOT NULL DEFAULT 0
            )
            """,
            # file_path আপেক্ষিক (relative) — source অনুযায়ী মূল ফোল্ডার আলাদা,
            # তাই অ্যাপ অন্য জায়গায় ইনস্টল হলেও পাথ ভাঙে না
            """
            CREATE TABLE IF NOT EXISTS wallpapers (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL REFERENCES wallpaper_categories(id) ON DELETE CASCADE,
                source      TEXT NOT NULL CHECK (source IN ('bundled', 'user')),
                file_path   TEXT NOT NULL,
                title       TEXT NOT NULL,
                width       INTEGER NOT NULL,
                height      INTEGER NOT NULL,
                file_size   INTEGER NOT NULL DEFAULT 0,
                sha1        TEXT,
                hidden      INTEGER NOT NULL DEFAULT 0,
                added_at    TEXT NOT NULL,
                UNIQUE (source, file_path)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_wallpapers_category ON wallpapers(category_id)",
            "CREATE INDEX IF NOT EXISTS idx_wallpapers_sha1 ON wallpapers(sha1)",
            """
            CREATE TABLE IF NOT EXISTS wallpaper_favorites (
                wallpaper_id INTEGER PRIMARY KEY REFERENCES wallpapers(id) ON DELETE CASCADE,
                added_at     TEXT NOT NULL
            )
            """,
            # প্রতিটি ওয়ালপেপার পরিবর্তনের রেকর্ড (Previous বাটন এটি ব্যবহার করে)
            """
            CREATE TABLE IF NOT EXISTS wallpaper_history (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                wallpaper_id INTEGER REFERENCES wallpapers(id) ON DELETE SET NULL,
                monitor      TEXT,
                reason       TEXT NOT NULL,
                applied_at   TEXT NOT NULL
            )
            """,
        ],
    ),
    (
        3,
        "create_folder_color_tables",
        [
            # প্রতিটি রং করা ফোল্ডারের বর্তমান অবস্থা + আগের অবস্থা (Restore-এর জন্য)
            """
            CREATE TABLE IF NOT EXISTS folder_customizations (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path         TEXT NOT NULL UNIQUE COLLATE NOCASE,
                color_key           TEXT NOT NULL,
                color_hex           TEXT,
                icon_file           TEXT NOT NULL,
                original_icon       TEXT,
                original_icon_index INTEGER NOT NULL DEFAULT 0,
                original_attributes INTEGER NOT NULL,
                applied_at          TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS folder_color_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                folder_path TEXT NOT NULL,
                action      TEXT NOT NULL CHECK (action IN ('apply', 'restore')),
                color_key   TEXT,
                color_hex   TEXT,
                at          TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS folder_favorite_colors (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                color_hex TEXT NOT NULL UNIQUE COLLATE NOCASE,
                added_at  TEXT NOT NULL
            )
            """,
        ],
    ),
    (
        4,
        "create_drive_tables",
        [
            # অ্যাপের Drive Monitor-এ কোনো ড্রাইভের বারের নিজস্ব রং (না থাকলে স্বয়ংক্রিয়)
            """
            CREATE TABLE IF NOT EXISTS drive_preferences (
                drive_letter  TEXT PRIMARY KEY,
                monitor_color TEXT,
                updated_at    TEXT NOT NULL
            )
            """,
            # File Explorer-এর আসল ড্রাইভ আইকন (আলাদা ফিচার) — Restore-এর জন্য আগের মান রাখা
            """
            CREATE TABLE IF NOT EXISTS drive_icon_customizations (
                drive_letter  TEXT PRIMARY KEY,
                mode          TEXT NOT NULL CHECK (mode IN ('color', 'auto')),
                color_hex     TEXT NOT NULL,
                icon_file     TEXT NOT NULL,
                original_icon TEXT,
                applied_at    TEXT NOT NULL
            )
            """,
        ],
    ),
    (
        5,
        "create_theme_tables",
        [
            # ব্যবহারকারীর তৈরি / Import করা থিম (তৈরি-করা থিমগুলো কোডে থাকে)
            """
            CREATE TABLE IF NOT EXISTS themes (
                id         TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                mode       TEXT NOT NULL CHECK (mode IN ('dark', 'light')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            # প্রতিটি কাস্টম থিমের রং (role = background, accent, text …)
            """
            CREATE TABLE IF NOT EXISTS custom_theme_colors (
                theme_id TEXT NOT NULL REFERENCES themes(id) ON DELETE CASCADE,
                role     TEXT NOT NULL,
                hex      TEXT NOT NULL,
                PRIMARY KEY (theme_id, role)
            )
            """,
        ],
    ),
    (
        6,
        "create_widget_tables",
        [
            # প্রতিটি ডেস্কটপ উইজেটের অবস্থা: চালু/বন্ধ, জায়গা, আকার, স্বচ্ছতা, রং, নিজস্ব অপশন (JSON)
            """
            CREATE TABLE IF NOT EXISTS widget_settings (
                widget_id     TEXT PRIMARY KEY,
                enabled       INTEGER NOT NULL DEFAULT 0,
                x             INTEGER,
                y             INTEGER,
                width         INTEGER,
                height        INTEGER,
                opacity       REAL NOT NULL DEFAULT 0.75,
                always_on_top INTEGER NOT NULL DEFAULT 0,
                locked        INTEGER NOT NULL DEFAULT 0,
                color         TEXT,
                options       TEXT NOT NULL DEFAULT '{}',
                updated_at    TEXT NOT NULL
            )
            """,
            # শর্টকাট উইজেটের সফটওয়্যার/ফোল্ডার
            """
            CREATE TABLE IF NOT EXISTS widget_shortcuts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL,
                target     TEXT NOT NULL,
                preset     TEXT,
                sort_order INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """,
        ],
    ),
    (
        7,
        "create_backup_history",
        [
            # প্রতিটি ব্যাকআপ ও রিস্টোরের রেকর্ড
            """
            CREATE TABLE IF NOT EXISTS backup_history (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                kind       TEXT NOT NULL CHECK (kind IN ('manual', 'auto', 'safety', 'restore')),
                file_path  TEXT NOT NULL,
                size       INTEGER NOT NULL DEFAULT 0,
                note       TEXT,
                created_at TEXT NOT NULL
            )
            """,
        ],
    ),
    # পরের ভার্সনে নতুন টেবিল এখানে নতুন ভার্সন হিসেবে আসবে।
]


def current_version(db: Database) -> int:
    row = db.fetchone("SELECT MAX(version) AS v FROM schema_migrations")
    return (row["v"] or 0) if row else 0


def run_migrations(db: Database) -> int:
    """বাকি থাকা Migration চালায়। ফেরত দেয় বর্তমান schema ভার্সন।"""
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {r["version"] for r in db.fetchall("SELECT version FROM schema_migrations")}

    for version, name, statements in sorted(MIGRATIONS):
        if version in applied:
            continue
        log.info("Migration চলছে: %s (%s)", version, name)
        with db.conn:  # একটি Migration-এর সব statement একসঙ্গে সফল বা একসঙ্গে বাতিল
            for sql in statements:
                db.conn.execute(sql)
            db.conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (version, name, datetime.now(timezone.utc).isoformat()),
            )

    return current_version(db)
