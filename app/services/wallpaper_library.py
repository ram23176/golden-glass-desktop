"""ওয়ালপেপার লাইব্রেরি — ক্যাটাগরি, ছবির তালিকা, ইমপোর্ট, Favorites, ইতিহাস।

দুই ধরনের ছবি:
- bundled: সফটওয়্যারের সঙ্গে আসা (assets/wallpapers/<category>/) — শুধু পড়া যায়;
  "মুছলে" আসলে লুকানো হয়, পরে ফিরিয়ে আনা যায়।
- user: ব্যবহারকারীর যোগ করা — %LOCALAPPDATA%\\GoldenGlassDesktop\\wallpapers-এ
  কপি করে রাখা হয়, তাই আসল ফাইল সরালেও গ্যালারি ঠিক থাকে।

রেজোলিউশন সবসময় ছবির আসল পিক্সেল পড়ে নির্ধারণ হয় — ফাইলের নাম বা দাবি দেখে নয়।
"""

import hashlib
import logging
import random
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from PySide6.QtGui import QImage, QImageReader

from app.database.connection import Database

log = logging.getLogger(__name__)

# (key, group) — ক্রম অনুযায়ী গ্যালারিতে দেখায়। নাম i18n.py-তে cat_<key>
CATEGORIES: list[tuple[str, str]] = [
    ("hanuman", "deity"),
    ("radha_krishna", "deity"),
    ("shiva", "deity"),
    ("ganesh", "deity"),
    ("durga", "deity"),
    ("shri_ram", "deity"),
    ("mountain", "other"),
    ("river", "other"),
    ("sunset", "other"),
    ("forest", "other"),
    ("space", "other"),
    ("golden_abstract", "other"),
    ("dark_glass", "other"),
    ("my_photos", "other"),
]
CATEGORY_KEYS = [k for k, _ in CATEGORIES]
DEFAULT_IMPORT_CATEGORY = "my_photos"

# Windows সরাসরি যেগুলো ওয়ালপেপার হিসেবে নিতে পারে
DIRECT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
# এগুলো ইমপোর্টের সময় উচ্চমানের JPG-তে রূপান্তর করা হয়
CONVERT_EXTENSIONS = {".webp", ".jfif", ".tif", ".tiff"}
SUPPORTED_EXTENSIONS = DIRECT_EXTENSIONS | CONVERT_EXTENSIONS

HISTORY_LIMIT = 500


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def resolution_code(width: int, height: int) -> str:
    """আসল পিক্সেল অনুযায়ী লেবেল। পোর্ট্রেট ছবির জন্য লম্বা/ছোট দিক তুলনা করা হয়।"""
    long_side, short_side = max(width, height), min(width, height)
    if long_side >= 3840 and short_side >= 2160:
        return "4k"
    if long_side >= 2560 and short_side >= 1440:
        return "2k"
    if long_side >= 1920 and short_side >= 1080:
        return "fhd"
    if long_side >= 1280 and short_side >= 720:
        return "hd"
    return "low"


def read_image_size(path: Path) -> tuple[int, int] | None:
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)
    size = reader.size()
    if not size.isValid() or size.width() <= 0:
        image = reader.read()          # কিছু ফরম্যাট header থেকে আকার দেয় না
        if image.isNull():
            return None
        return image.width(), image.height()
    return size.width(), size.height()


def file_sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def make_title(path: Path) -> str:
    title = re.sub(r"[_\s]+", " ", path.stem).strip()
    return (title or path.stem)[:80]


def _safe_stem(stem: str) -> str:
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", stem).strip(" .")
    return (stem or "wallpaper")[:60]


# ---------------- ইমপোর্ট (আলাদা থ্রেডে চলে — এখানে কোনো DB কাজ নেই) ----------------

@dataclass
class ImportResult:
    status: str                 # added | duplicate | unsupported | error
    source: str
    rel_path: str = ""
    title: str = ""
    width: int = 0
    height: int = 0
    file_size: int = 0
    sha1: str = ""
    message: str = ""


def prepare_import(src: Path, category: str, user_root: Path, known_sha1: set[str]) -> ImportResult:
    """একটি ছবি যাচাই করে ব্যবহারকারীর ফোল্ডারে কপি করে।"""
    src = Path(src)
    if not src.is_file() or src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return ImportResult("unsupported", str(src))
    dims = read_image_size(src)
    if dims is None:
        return ImportResult("unsupported", str(src), message="ছবি পড়া যায়নি")

    sha = file_sha1(src)
    if sha in known_sha1:
        return ImportResult("duplicate", str(src))

    dest_dir = user_root / category
    dest_dir.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    if ext in DIRECT_EXTENSIONS:
        dest = dest_dir / f"{_safe_stem(src.stem)}_{sha[:8]}{ext}"
        shutil.copy2(src, dest)
    else:
        dest = dest_dir / f"{_safe_stem(src.stem)}_{sha[:8]}.jpg"
        reader = QImageReader(str(src))
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull() or not image.convertToFormat(QImage.Format.Format_RGB32).save(str(dest), "JPG", 95):
            return ImportResult("error", str(src), message="রূপান্তর ব্যর্থ")

    known_sha1.add(sha)
    return ImportResult(
        "added", str(src),
        rel_path=f"{category}/{dest.name}",
        title=make_title(src),
        width=dims[0], height=dims[1],
        file_size=dest.stat().st_size,
        sha1=sha,
    )


# ---------------- পরবর্তী ছবি বাছাই (Auto Changer) ----------------

def pick_next(pool: list[int], current: int | None, order: str,
              recent: list[int] | None = None, rng: random.Random | None = None) -> int | None:
    if not pool:
        return None
    rng = rng or random
    if order == "random":
        recent_set = set(recent or [])
        candidates = [i for i in pool if i != current and i not in recent_set]
        candidates = candidates or [i for i in pool if i != current] or pool
        return rng.choice(candidates)
    if current in pool:
        return pool[(pool.index(current) + 1) % len(pool)]
    return pool[0]


def pick_many(pool: list[int], current: int | None, order: str, count: int,
              rng: random.Random | None = None) -> list[int]:
    """একাধিক মনিটরের জন্য — সম্ভব হলে প্রতিটিতে আলাদা ছবি।"""
    if not pool or count <= 0:
        return []
    rng = rng or random
    if order == "random":
        chosen = rng.sample(pool, min(count, len(pool)))
    else:
        start = (pool.index(current) + 1) if current in pool else 0
        chosen = [pool[(start + i) % len(pool)] for i in range(min(count, len(pool)))]
    while len(chosen) < count:        # মনিটর বেশি, ছবি কম হলে পুনরাবৃত্তি
        chosen.append(chosen[len(chosen) % len(pool)])
    return chosen


# ---------------- ডেটাবেস ----------------

class WallpaperLibrary:
    def __init__(self, db: Database, bundled_dir: Path, user_dir: Path):
        self.db = db
        self.bundled_dir = Path(bundled_dir)
        self.user_dir = Path(user_dir)

    # ---- ক্যাটাগরি ----
    def ensure_categories(self) -> None:
        for order, (key, group) in enumerate(CATEGORIES):
            self.db.execute(
                """
                INSERT INTO wallpaper_categories (key, group_name, sort_order) VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET group_name = excluded.group_name,
                                               sort_order = excluded.sort_order
                """,
                (key, group, order),
            )

    def _category_id(self, key: str) -> int | None:
        row = self.db.fetchone("SELECT id FROM wallpaper_categories WHERE key = ?", (key,))
        return row["id"] if row else None

    # ---- পাথ ----
    def resolve(self, source: str, rel_path: str) -> Path:
        base = self.bundled_dir if source == "bundled" else self.user_dir
        return base / Path(rel_path)

    # ---- ফোল্ডারের সঙ্গে মিলানো ----
    def sync_bundled(self) -> tuple[int, int]:
        """assets/wallpapers-এর নতুন ছবি যোগ করে, মুছে যাওয়াগুলো সরায়।"""
        existing = {
            r["file_path"]: r["id"]
            for r in self.db.fetchall("SELECT id, file_path FROM wallpapers WHERE source = 'bundled'")
        }
        found: set[str] = set()
        added = 0
        for key in CATEGORY_KEYS:
            folder = self.bundled_dir / key
            if not folder.is_dir():
                continue
            cat_id = self._category_id(key)
            for f in sorted(folder.iterdir()):
                if not f.is_file() or f.suffix.lower() not in DIRECT_EXTENSIONS:
                    continue
                rel = f"{key}/{f.name}"
                found.add(rel)
                if rel in existing:
                    continue
                dims = read_image_size(f)
                if dims is None:
                    log.warning("ছবি পড়া যায়নি, বাদ দেওয়া হলো: %s", f)
                    continue
                self.db.execute(
                    """
                    INSERT INTO wallpapers (category_id, source, file_path, title, width, height,
                                            file_size, added_at)
                    VALUES (?, 'bundled', ?, ?, ?, ?, ?, ?)
                    """,
                    (cat_id, rel, make_title(f), dims[0], dims[1], f.stat().st_size, _now()),
                )
                added += 1
        removed = 0
        for rel, wid in existing.items():
            if rel not in found:
                self.db.execute("DELETE FROM wallpapers WHERE id = ?", (wid,))
                removed += 1
        if added or removed:
            log.info("Bundled ওয়ালপেপার: %s নতুন, %s সরানো হয়েছে", added, removed)
        return added, removed

    def prune_missing_user(self) -> int:
        """ব্যবহারকারী নিজে ফাইল মুছে ফেললে ডেটাবেস থেকেও সরানো।"""
        removed = 0
        for r in self.db.fetchall("SELECT id, file_path FROM wallpapers WHERE source = 'user'"):
            if not self.resolve("user", r["file_path"]).is_file():
                self.db.execute("DELETE FROM wallpapers WHERE id = ?", (r["id"],))
                removed += 1
        return removed

    def add_user(self, result: ImportResult, category: str) -> int:
        cur = self.db.execute(
            """
            INSERT INTO wallpapers (category_id, source, file_path, title, width, height,
                                    file_size, sha1, added_at)
            VALUES (?, 'user', ?, ?, ?, ?, ?, ?, ?)
            """,
            (self._category_id(category), result.rel_path, result.title, result.width,
             result.height, result.file_size, result.sha1, _now()),
        )
        return cur.lastrowid

    def known_sha1s(self) -> set[str]:
        return {r["sha1"] for r in self.db.fetchall("SELECT sha1 FROM wallpapers WHERE sha1 IS NOT NULL")}

    # ---- পড়া ----
    _SELECT = """
        SELECT w.*, c.key AS category, (f.wallpaper_id IS NOT NULL) AS favorite
        FROM wallpapers w
        JOIN wallpaper_categories c ON c.id = w.category_id
        LEFT JOIN wallpaper_favorites f ON f.wallpaper_id = w.id
    """

    def _to_dict(self, r) -> dict:
        return {
            "id": r["id"],
            "category": r["category"],
            "source": r["source"],
            "title": r["title"],
            "width": r["width"],
            "height": r["height"],
            "file_size": r["file_size"],
            "favorite": bool(r["favorite"]),
            "hidden": bool(r["hidden"]),
            "resolution": resolution_code(r["width"], r["height"]),
            "path": str(self.resolve(r["source"], r["file_path"])),
        }

    def query(self, category: str = "all", search: str = "", favorites_only: bool = False,
             search_categories: list[str] | None = None) -> list[dict]:
        sql = self._SELECT + " WHERE w.hidden = 0"
        params: list = []
        if category not in ("all", "favorites"):
            sql += " AND c.key = ?"
            params.append(category)
        if category == "favorites" or favorites_only:
            sql += " AND f.wallpaper_id IS NOT NULL"
        if search:
            cats = search_categories or []
            placeholders = ",".join("?" * len(cats)) or "''"
            sql += f" AND (w.title LIKE ? OR c.key IN ({placeholders}))"
            params.append(f"%{search}%")
            params.extend(cats)
        sql += " ORDER BY c.sort_order, w.id"
        return [self._to_dict(r) for r in self.db.fetchall(sql, params)]

    def get(self, wallpaper_id: int) -> dict | None:
        r = self.db.fetchone(self._SELECT + " WHERE w.id = ?", (wallpaper_id,))
        return self._to_dict(r) if r else None

    def counts(self) -> dict[str, int]:
        result = {key: 0 for key in CATEGORY_KEYS}
        for r in self.db.fetchall(
            """
            SELECT c.key, COUNT(w.id) AS n FROM wallpaper_categories c
            LEFT JOIN wallpapers w ON w.category_id = c.id AND w.hidden = 0
            GROUP BY c.key
            """
        ):
            result[r["key"]] = r["n"]
        result["all"] = sum(result[k] for k in CATEGORY_KEYS)
        result["favorites"] = self.db.fetchone(
            """SELECT COUNT(*) AS n FROM wallpaper_favorites f
               JOIN wallpapers w ON w.id = f.wallpaper_id WHERE w.hidden = 0"""
        )["n"]
        result["hidden"] = self.db.fetchone("SELECT COUNT(*) AS n FROM wallpapers WHERE hidden = 1")["n"]
        return result

    def rotation_pool(self, category: str, favorites_only: bool) -> list[int]:
        return [w["id"] for w in self.query(category, favorites_only=favorites_only)]

    # ---- পরিবর্তন ----
    def set_favorite(self, wallpaper_id: int, favorite: bool) -> None:
        if favorite:
            self.db.execute(
                "INSERT OR IGNORE INTO wallpaper_favorites (wallpaper_id, added_at) VALUES (?, ?)",
                (wallpaper_id, _now()),
            )
        else:
            self.db.execute("DELETE FROM wallpaper_favorites WHERE wallpaper_id = ?", (wallpaper_id,))

    def remove(self, wallpaper_id: int) -> str | None:
        """user ছবি → ডেটাবেস ও কপি করা ফাইল মোছে ('deleted')।
        bundled ছবি → শুধু লুকায় ('hidden'), কারণ Program Files-এ লেখা উচিত নয়।"""
        w = self.get(wallpaper_id)
        if w is None:
            return None
        if w["source"] == "bundled":
            self.db.execute("UPDATE wallpapers SET hidden = 1 WHERE id = ?", (wallpaper_id,))
            return "hidden"
        self.db.execute("DELETE FROM wallpapers WHERE id = ?", (wallpaper_id,))
        try:
            Path(w["path"]).unlink(missing_ok=True)
        except OSError as exc:
            log.warning("ফাইল মোছা যায়নি: %s (%s)", w["path"], exc)
        return "deleted"

    def restore_hidden(self) -> int:
        cur = self.db.execute("UPDATE wallpapers SET hidden = 0 WHERE hidden = 1")
        return cur.rowcount

    # ---- ইতিহাস ----
    def record_history(self, wallpaper_id: int, reason: str, monitor: str | None = None) -> None:
        self.db.execute(
            "INSERT INTO wallpaper_history (wallpaper_id, monitor, reason, applied_at) VALUES (?, ?, ?, ?)",
            (wallpaper_id, monitor, reason, _now()),
        )
        self.db.execute(
            """DELETE FROM wallpaper_history WHERE id NOT IN
               (SELECT id FROM wallpaper_history ORDER BY id DESC LIMIT ?)""",
            (HISTORY_LIMIT,),
        )

    def recent_history_ids(self, limit: int = 30) -> list[int]:
        """পুরনো → নতুন ক্রমে (শেষেরটি সবচেয়ে সাম্প্রতিক)।"""
        rows = self.db.fetchall(
            """SELECT wallpaper_id FROM wallpaper_history
               WHERE wallpaper_id IS NOT NULL ORDER BY id DESC LIMIT ?""",
            (limit,),
        )
        return [r["wallpaper_id"] for r in reversed(rows)]
