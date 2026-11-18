"""SQLite ডেটাবেস সংযোগ।

sqlite3 Python-এর সঙ্গেই আসে, আলাদা কিছু ইনস্টল করতে হয় না।
ডেটাবেস ফাইল: %LOCALAPPDATA%\\GoldenGlassDesktop\\goldenglass.db
"""

import logging
import sqlite3
from pathlib import Path
from typing import Any, Iterable

log = logging.getLogger(__name__)


class Database:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path))
        self.closed = False
        try:
            self.conn.row_factory = sqlite3.Row          # কলামের নাম দিয়ে মান পড়া যায়
            self.conn.execute("PRAGMA foreign_keys = ON")
            if str(self.path) != ":memory:":
                self.conn.execute("PRAGMA journal_mode = WAL")  # দ্রুত ও নিরাপদ লেখা
        except sqlite3.DatabaseError:
            self.close()      # ফাইল খোলা রেখে দিলে Windows সেটি সরাতে দেয় না
            raise

    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor | None:
        if self.closed:          # অ্যাপ বন্ধের শেষ মুহূর্তে কোনো লেখা এলে নিঃশব্দে বাদ
            log.debug("বন্ধ ডেটাবেসে লেখা বাদ: %s", sql.split()[0] if sql.split() else sql)
            return None
        with self.conn:                                  # স্বয়ংক্রিয় commit/rollback
            return self.conn.execute(sql, tuple(params))

    def fetchone(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
        if self.closed:
            return None
        return self.conn.execute(sql, tuple(params)).fetchone()

    def fetchall(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        if self.closed:
            return []
        return self.conn.execute(sql, tuple(params)).fetchall()

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.conn.close()


def open_database(path: Path | str) -> tuple[Database, Path | None]:
    """ডেটাবেস খোলে। ফাইল নষ্ট হলে (যেমন লেখার মাঝে বিদ্যুৎ চলে গেলে) সেটি মুছে না ফেলে
    'goldenglass.db.corrupt-<সময়>' নামে সরিয়ে রেখে নতুন ডেটাবেস তৈরি করে।
    ফেরত দেয়: (ডেটাবেস, সরিয়ে রাখা নষ্ট ফাইলের পাথ অথবা None)।"""
    path = Path(path)
    try:
        db = Database(path)
        ok = db.conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        if ok:
            return db, None
        db.close()
    except sqlite3.DatabaseError as exc:
        log.error("ডেটাবেস নষ্ট: %s (%s)", path, exc)
    from datetime import datetime
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    moved = path.with_name(f"{path.name}.corrupt-{stamp}")
    path.replace(moved)
    for suffix in ("-wal", "-shm"):                    # WAL ফাইলও সরিয়ে রাখা
        extra = path.with_name(path.name + suffix)
        if extra.exists():
            extra.replace(path.with_name(moved.name + suffix))
    log.warning("নষ্ট ডেটাবেস সরিয়ে রাখা হয়েছে: %s — নতুন ডেটাবেস তৈরি হচ্ছে", moved)
    return Database(path), moved
