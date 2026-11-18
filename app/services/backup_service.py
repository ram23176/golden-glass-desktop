"""ব্যাকআপ ও রিস্টোর।

ব্যাকআপ ফাইল (.ggbackup) আসলে একটি ZIP:
    manifest.json        — ফরম্যাট, অ্যাপ ও ডেটাবেসের ভার্সন, তারিখ
    goldenglass.db       — সব সেটিংস, থিম, ওয়ালপেপারের তালিকা, প্রিয়, ফোল্ডার রঙের রেকর্ড, উইজেট …
    wallpapers/…         — (ঐচ্ছিক) ব্যবহারকারীর যোগ করা ছবি

নিরাপত্তা:
- ডেটাবেসের কপি SQLite-এর নিজস্ব backup API দিয়ে — অ্যাপ চলাকালীনও কপি নষ্ট হয় না
- রিস্টোরের আগে যাচাই: ফরম্যাট, ভার্সন, integrity_check, ক্ষতিকর পাথ (zip slip), অতিরিক্ত বড় ফাইল
- রিস্টোরের আগে বর্তমান অবস্থার "নিরাপত্তা ব্যাকআপ" নেওয়া হয়
"""

import json
import logging
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from app.core import app_info

log = logging.getLogger(__name__)

BACKUP_FORMAT = "golden-glass-backup"
BACKUP_EXT = ".ggbackup"
DB_NAME = "goldenglass.db"
MAX_MEMBERS = 20_000
MAX_TOTAL_BYTES = 8 * 1024 ** 3          # ৮ GB — এর বেশি হলে সন্দেহজনক (zip bomb)
KEEP_AUTO_BACKUPS = 3


class BackupError(Exception):
    """i18n key সহ Error (যেমন 'bk_err_format')।"""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def default_name(prefix: str = "GoldenGlass-Backup") -> str:
    return f"{prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S')}{BACKUP_EXT}"


def _schema_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
        return int(row[0] or 0)
    except sqlite3.Error:
        return 0


def wallpaper_stats(wallpaper_dir: Path) -> tuple[int, int]:
    files = [f for f in Path(wallpaper_dir).rglob("*") if f.is_file()] if Path(wallpaper_dir).is_dir() else []
    return len(files), sum(f.stat().st_size for f in files)


# ---------------- ব্যাকআপ তৈরি ----------------

def create_backup(db_path: Path, wallpaper_dir: Path, dest: Path, include_wallpapers: bool) -> dict:
    """যেকোনো থ্রেড থেকে চালানো যায় (নিজস্ব ডেটাবেস সংযোগ ব্যবহার করে)। ফলাফলের বিবরণ ফেরত দেয়।"""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path(tempfile.mkdtemp(prefix="gg_backup_"))
    try:
        snapshot = tmp_dir / DB_NAME
        src = sqlite3.connect(str(db_path))
        dst = sqlite3.connect(str(snapshot))
        try:
            src.backup(dst)                      # চলমান ডেটাবেসের সুসংগত কপি
            schema = _schema_version(dst)
        finally:
            dst.close()
            src.close()

        count, size = wallpaper_stats(wallpaper_dir) if include_wallpapers else (0, 0)
        manifest = {
            "format": BACKUP_FORMAT,
            "version": 1,
            "app": app_info.APP_NAME,
            "app_version": app_info.APP_VERSION,
            "schema_version": schema,
            "created_at": _now().isoformat(),
            "includes_wallpapers": bool(include_wallpapers),
            "wallpaper_count": count,
            "wallpaper_bytes": size,
        }
        partial = dest.with_suffix(dest.suffix + ".part")    # অর্ধেক লেখা ফাইল যেন আসল নামে না থাকে
        with zipfile.ZipFile(partial, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            zf.write(snapshot, DB_NAME)
            if include_wallpapers and Path(wallpaper_dir).is_dir():
                for f in sorted(Path(wallpaper_dir).rglob("*")):
                    if f.is_file():
                        arc = PurePosixPath("wallpapers", *f.relative_to(wallpaper_dir).parts)
                        # ছবি আগেই সংকুচিত — আবার সংকোচন করলে শুধু সময় নষ্ট
                        zf.write(f, str(arc), compress_type=zipfile.ZIP_STORED)
        partial.replace(dest)
        log.info("ব্যাকআপ তৈরি: %s (%s ছবি)", dest, count)
        return {"path": str(dest), "size": dest.stat().st_size, "manifest": manifest}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def prune_auto_backups(folder: Path, keep: int = KEEP_AUTO_BACKUPS) -> list[str]:
    files = sorted(Path(folder).glob(f"GoldenGlass-Auto-*{BACKUP_EXT}"), key=lambda p: p.name, reverse=True)
    removed = []
    for f in files[keep:]:
        try:
            f.unlink()
            removed.append(str(f))
        except OSError:
            pass
    return removed


# ---------------- যাচাই ----------------

def _safe_member(name: str) -> PurePosixPath | None:
    """ZIP-এর ভেতরের পাথ নিরাপদ কি না (../ বা পুরো পাথ হলে বাদ)।"""
    p = PurePosixPath(name.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts:
        return None
    # কোনো অংশে ':' থাকলে (ড্রাইভ অক্ষর বা NTFS-এর লুকানো stream) বা অদ্ভুত নাম হলে বাদ
    if any(":" in part or part.strip(" .") == "" for part in p.parts):
        return None
    return p


def inspect_backup(path: Path, current_schema: int) -> dict:
    """ফাইলটি পড়ে ও যাচাই করে manifest ফেরত দেয়; সমস্যা হলে BackupError।"""
    path = Path(path)
    if not path.is_file():
        raise BackupError("bk_err_missing")
    try:
        zf = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError):
        raise BackupError("bk_err_format") from None
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_MEMBERS or sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
            raise BackupError("bk_err_format")
        names = {i.filename for i in infos}
        if "manifest.json" not in names or DB_NAME not in names:
            raise BackupError("bk_err_format")
        try:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise BackupError("bk_err_format") from None
        if not isinstance(manifest, dict) or manifest.get("format") != BACKUP_FORMAT:
            raise BackupError("bk_err_format")
        if int(manifest.get("schema_version", 0)) > current_schema:
            raise BackupError("bk_err_newer")          # নতুন ভার্সনের অ্যাপে তৈরি — পুরনো অ্যাপ বুঝবে না
        manifest["file_size"] = path.stat().st_size
        manifest["file_name"] = path.name
        return manifest


def _extract_db(zf: zipfile.ZipFile, tmp_dir: Path) -> Path:
    target = tmp_dir / DB_NAME
    with zf.open(DB_NAME) as src, open(target, "wb") as dst:
        shutil.copyfileobj(src, dst)
    conn = sqlite3.connect(str(target))
    try:
        ok = conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        conn.execute("SELECT COUNT(*) FROM app_settings").fetchone()
    except sqlite3.Error:
        ok = False
    finally:
        conn.close()
    if not ok:
        raise BackupError("bk_err_corrupt")
    return target


# ---------------- রিস্টোর ----------------

def restore_backup(path: Path, live_conn: sqlite3.Connection, wallpaper_dir: Path, current_schema: int) -> dict:
    """যাচাই → ডেটাবেস প্রতিস্থাপন (SQLite backup API দিয়ে, চলমান সংযোগেই) → ছবি ফেরত।
    এরপর অ্যাপ রিস্টার্ট করা উচিত, যাতে সব অংশ নতুন সেটিংস পড়ে।"""
    manifest = inspect_backup(path, current_schema)
    tmp_dir = Path(tempfile.mkdtemp(prefix="gg_restore_"))
    try:
        with zipfile.ZipFile(path) as zf:
            db_copy = _extract_db(zf, tmp_dir)
            src = sqlite3.connect(str(db_copy))
            try:
                src.backup(live_conn)            # পুরো ডেটাবেস একবারে প্রতিস্থাপন
            finally:
                src.close()

            restored_images = 0
            wallpaper_dir = Path(wallpaper_dir)
            root = wallpaper_dir.resolve()
            for info in zf.infolist():
                member = _safe_member(info.filename)
                if member is None or info.is_dir() or not member.parts or member.parts[0] != "wallpapers":
                    continue
                target = wallpaper_dir.joinpath(*member.parts[1:]).resolve()
                if root not in target.parents:     # zip slip থেকে সুরক্ষা
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as s, open(target, "wb") as d:
                    shutil.copyfileobj(s, d)
                restored_images += 1
        log.info("রিস্টোর সম্পন্ন: %s (%s ছবি)", path, restored_images)
        manifest["restored_images"] = restored_images
        return manifest
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
