"""গ্যালারির ছোট প্রিভিউ ছবি (thumbnail) — "image://thumb/<wallpaper id>"।

4K ছবি সরাসরি গ্রিডে লোড করলে অনেক RAM ও সময় লাগে। তাই প্রথমবার ৪৮০px চওড়া
একটি JPG তৈরি করে %LOCALAPPDATA%\\GoldenGlassDesktop\\thumbnails-এ রাখা হয়;
পরের বার সেটিই সরাসরি লোড হয় — কম ক্ষমতার PC-তেও গ্যালারি দ্রুত খোলে।

QML Image { asynchronous: true } দিলে এটি আলাদা থ্রেডে চলে, তাই UI আটকায় না।
(এখানে ডেটাবেস ব্যবহার করা হয় না — SQLite সংযোগ এক থ্রেডেই ব্যবহার করা উচিত।)
"""

import hashlib
import logging
import threading
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtQuick import QQuickImageProvider

log = logging.getLogger(__name__)

THUMB_WIDTH = 480


def cache_key(path: Path) -> str:
    st = path.stat()
    return hashlib.sha1(f"{path}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:24]


class ThumbnailProvider(QQuickImageProvider):
    def __init__(self, cache_dir: Path):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._dir = Path(cache_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._index: dict[int, str] = {}
        self._lock = threading.Lock()

    def set_index(self, mapping: dict[int, str]) -> None:
        """wallpaper id → ফাইলের পূর্ণ পাথ (controller থেকে আপডেট হয়)।"""
        with self._lock:
            self._index = dict(mapping)

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        try:
            wid = int(image_id.split("/")[0])
        except ValueError:
            return QImage()
        with self._lock:
            path = self._index.get(wid)
        image = self._load_or_create(Path(path)) if path else QImage()
        try:
            size.setWidth(image.width())
            size.setHeight(image.height())
        except (AttributeError, TypeError):
            pass
        return image

    def _load_or_create(self, path: Path) -> QImage:
        try:
            cached = self._dir / f"{cache_key(path)}.jpg"
        except OSError:
            return QImage()
        if cached.is_file():
            image = QImage(str(cached))
            if not image.isNull():
                return image

        reader = QImageReader(str(path))
        reader.setDecideFormatFromContent(True)
        reader.setAutoTransform(True)
        original = reader.size()
        if original.isValid() and original.width() > THUMB_WIDTH:
            reader.setScaledSize(QSize(THUMB_WIDTH, max(1, round(original.height() * THUMB_WIDTH / original.width()))))
        image = reader.read()
        if image.isNull():
            log.warning("Thumbnail তৈরি ব্যর্থ: %s (%s)", path, reader.errorString())
            return QImage()
        image = image.convertToFormat(QImage.Format.Format_RGB32)
        image.save(str(cached), "JPG", 85)
        return image

    def cleanup(self, valid_paths: list[str]) -> int:
        """যেসব thumbnail-এর মূল ছবি আর নেই সেগুলো মুছে ডিস্ক পরিষ্কার রাখে।"""
        keep = set()
        for p in valid_paths:
            try:
                keep.add(cache_key(Path(p)) + ".jpg")
            except OSError:
                pass
        removed = 0
        for f in self._dir.glob("*.jpg"):
            if f.name not in keep:
                try:
                    f.unlink()
                    removed += 1
                except OSError:
                    pass
        return removed
