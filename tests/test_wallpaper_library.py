"""Wallpaper Library-র টেস্ট: রেজোলিউশন লেবেল, ইমপোর্ট, ডুপ্লিকেট, মুছে ফেলা/লুকানো,
Favorites, ইতিহাস ও Auto Changer-এর পরবর্তী ছবি বাছাই।
(Windows-এর আসল ওয়ালপেপার এখানে বদলানো হয় না।)"""

import random

import pytest
from PySide6.QtGui import QColor, QImage

from app.database.connection import Database
from app.database.migrations import run_migrations
from app.services.wallpaper_library import (
    HISTORY_LIMIT, WallpaperLibrary, pick_many, pick_next, prepare_import, resolution_code,
)


def make_image(path, w, h, color="#FF8800", fmt=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor(color))
    assert img.save(str(path), fmt)
    return path


@pytest.fixture
def lib(tmp_path, qapp):
    db = Database(tmp_path / "t.db")
    run_migrations(db)
    library = WallpaperLibrary(db, tmp_path / "bundled", tmp_path / "user")
    library.ensure_categories()
    return library


# ---------------- রেজোলিউশন ----------------
@pytest.mark.parametrize("w,h,code", [
    (3840, 2160, "4k"), (5120, 2880, "4k"),
    (2560, 1440, "2k"), (3840, 1600, "2k"),     # আল্ট্রাওয়াইড: ছোট দিক 2160-এর কম
    (1920, 1080, "fhd"), (1920, 1200, "fhd"),
    (1672, 941, "hd"), (1280, 720, "hd"),
    (1080, 1920, "fhd"),                         # পোর্ট্রেট
    (800, 600, "low"),
])
def test_resolution_code(w, h, code):
    assert resolution_code(w, h) == code


def test_upscale_claim_not_trusted(tmp_path, lib):
    """ফাইলের নামে '4K' লেখা থাকলেও আসল পিক্সেল দেখে লেবেল হয়।"""
    make_image(tmp_path / "bundled" / "space" / "galaxy_4K_ultra.png", 1280, 720)
    lib.sync_bundled()
    (w,) = lib.query("space")
    assert w["resolution"] == "hd"


# ---------------- Bundled ফোল্ডার ----------------
def test_sync_bundled_adds_and_removes(tmp_path, lib):
    a = make_image(tmp_path / "bundled" / "hanuman" / "a.png", 1920, 1080)
    make_image(tmp_path / "bundled" / "shiva" / "b.jpg", 3840, 2160, fmt="JPG")
    (tmp_path / "bundled" / "shiva" / "notes.txt").write_text("not an image")
    assert lib.sync_bundled() == (2, 0)
    assert lib.sync_bundled() == (0, 0)            # দ্বিতীয়বার কিছু বদলায় না
    counts = lib.counts()
    assert counts["hanuman"] == 1 and counts["shiva"] == 1 and counts["all"] == 2
    a.unlink()
    assert lib.sync_bundled() == (0, 1)
    assert lib.counts()["all"] == 1


def test_bundled_remove_only_hides(tmp_path, lib):
    f = make_image(tmp_path / "bundled" / "river" / "r.png", 1920, 1080)
    lib.sync_bundled()
    wid = lib.query()[0]["id"]
    assert lib.remove(wid) == "hidden"
    assert f.exists()                              # আসল ফাইল অক্ষত
    assert lib.query() == [] and lib.counts()["hidden"] == 1
    assert lib.restore_hidden() == 1
    assert len(lib.query()) == 1


# ---------------- ইমপোর্ট ----------------
def test_import_copies_and_detects_duplicates(tmp_path, lib):
    src = make_image(tmp_path / "pics" / "my photo.png", 2560, 1440)
    known = lib.known_sha1s()
    r = prepare_import(src, "my_photos", lib.user_dir, known)
    assert r.status == "added" and r.width == 2560 and r.title == "my photo"
    wid = lib.add_user(r, "my_photos")
    w = lib.get(wid)
    assert w["resolution"] == "2k" and w["source"] == "user"
    assert (lib.user_dir / r.rel_path).is_file()

    again = prepare_import(src, "sunset", lib.user_dir, lib.known_sha1s())
    assert again.status == "duplicate"


def test_import_rejects_non_images(tmp_path, lib):
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"this is not a png")
    assert prepare_import(fake, "my_photos", lib.user_dir, set()).status == "unsupported"
    txt = tmp_path / "a.txt"
    txt.write_text("x")
    assert prepare_import(txt, "my_photos", lib.user_dir, set()).status == "unsupported"


def test_webp_is_converted_to_jpg(tmp_path, lib):
    src = make_image(tmp_path / "pics" / "w.webp", 1920, 1080, fmt="WEBP")
    r = prepare_import(src, "space", lib.user_dir, set())
    assert r.status == "added" and r.rel_path.endswith(".jpg")


def test_user_delete_removes_copy_not_original(tmp_path, lib):
    src = make_image(tmp_path / "pics" / "keep.png", 1920, 1080)
    r = prepare_import(src, "my_photos", lib.user_dir, set())
    wid = lib.add_user(r, "my_photos")
    copy = lib.user_dir / r.rel_path
    assert lib.remove(wid) == "deleted"
    assert not copy.exists() and src.exists()


def test_prune_missing_user_files(tmp_path, lib):
    r = prepare_import(make_image(tmp_path / "p" / "x.png", 1920, 1080), "my_photos", lib.user_dir, set())
    lib.add_user(r, "my_photos")
    (lib.user_dir / r.rel_path).unlink()
    assert lib.prune_missing_user() == 1
    assert lib.query() == []


# ---------------- Favorites, সার্চ, ইতিহাস ----------------
def test_favorites_and_rotation_pool(tmp_path, lib):
    for i in range(3):
        make_image(tmp_path / "bundled" / "sunset" / f"s{i}.png", 1920, 1080, color=f"#00{i}000")
    lib.sync_bundled()
    ids = [w["id"] for w in lib.query()]
    lib.set_favorite(ids[1], True)
    assert lib.rotation_pool("all", favorites_only=True) == [ids[1]]
    assert lib.rotation_pool("sunset", favorites_only=False) == ids
    assert lib.rotation_pool("shiva", favorites_only=False) == []
    assert lib.counts()["favorites"] == 1
    lib.set_favorite(ids[1], False)
    assert lib.counts()["favorites"] == 0


def test_search_by_title_and_category(tmp_path, lib):
    make_image(tmp_path / "bundled" / "mountain" / "Everest_dawn.png", 1920, 1080)
    make_image(tmp_path / "bundled" / "river" / "ganga.png", 1920, 1080, color="#0000FF")
    lib.sync_bundled()
    assert [w["title"] for w in lib.query(search="everest")] == ["Everest dawn"]
    assert [w["title"] for w in lib.query(search="zzz", search_categories=["river"])] == ["ganga"]


def test_history_is_capped(tmp_path, lib):
    make_image(tmp_path / "bundled" / "space" / "a.png", 1920, 1080)
    lib.sync_bundled()
    wid = lib.query()[0]["id"]
    for _ in range(HISTORY_LIMIT + 20):
        lib.record_history(wid, "auto")
    n = lib.db.fetchone("SELECT COUNT(*) AS n FROM wallpaper_history")["n"]
    assert n == HISTORY_LIMIT


# ---------------- পরবর্তী ছবি বাছাই ----------------
def test_pick_next_sequential_wraps():
    pool = [10, 20, 30]
    assert pick_next(pool, None, "sequential") == 10
    assert pick_next(pool, 10, "sequential") == 20
    assert pick_next(pool, 30, "sequential") == 10
    assert pick_next(pool, 99, "sequential") == 10   # বর্তমানটি তালিকায় নেই
    assert pick_next([], 1, "sequential") is None


def test_pick_next_random_never_repeats_current():
    rng = random.Random(42)
    pool = [1, 2, 3, 4]
    for _ in range(200):
        assert pick_next(pool, 2, "random", rng=rng) != 2
    assert pick_next([7], 7, "random", rng=rng) == 7  # একটিই ছবি থাকলে সেটিই


def test_pick_many_for_monitors():
    assert pick_many([1, 2, 3], 1, "sequential", 2) == [2, 3]
    assert pick_many([1, 2], None, "sequential", 3) == [1, 2, 1]
    chosen = pick_many([1, 2, 3, 4], None, "random", 3, rng=random.Random(1))
    assert len(chosen) == 3 and len(set(chosen)) == 3
