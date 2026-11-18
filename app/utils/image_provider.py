"""QML-এ "image://wallpaper/..." ঠিকানায় বর্তমান Windows ওয়ালপেপার সরবরাহ করে।

কেন সরাসরি file:/// নয়?
- Windows-এর TranscodedWallpaper ফাইলের কোনো extension নেই; এখানে
  ফাইলের ভেতরের ডেটা দেখে ফরম্যাট চেনা হয়।
- 4K ছবিকে প্রয়োজনীয় ছোট আকারে decode করা হয় — কম RAM লাগে।
"""

import logging
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtQuick import QQuickImageProvider

log = logging.getLogger(__name__)


class WallpaperImageProvider(QQuickImageProvider):
    def __init__(self, path_getter: Callable[[], Path | None]):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._path_getter = path_getter

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        path = self._path_getter()
        if path is None:
            return QImage()

        reader = QImageReader(str(path))
        reader.setDecideFormatFromContent(True)
        reader.setAutoTransform(True)

        original = reader.size()
        if original.isValid() and requested_size.isValid() and requested_size.width() > 0:
            # requested আকার পুরোপুরি ঢেকে দেয় এমন আকারে (aspect ঠিক রেখে) decode
            target = original.scaled(requested_size, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
            if target.width() < original.width():
                reader.setScaledSize(target)

        image = reader.read()
        if image.isNull():
            log.warning("ওয়ালপেপার পড়া যায়নি: %s (%s)", path, reader.errorString())
            return QImage()

        try:
            size.setWidth(image.width())
            size.setHeight(image.height())
        except (AttributeError, TypeError):
            pass
        return image
