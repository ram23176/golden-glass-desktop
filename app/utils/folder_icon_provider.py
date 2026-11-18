"""QML-এর জন্য দুটি image provider:

- "image://foldericon/<RRGGBB>"  → নির্বাচিত রঙে আমাদের ফোল্ডার আইকনের প্রিভিউ
- "image://shellicon/<id>/<ver>" → Explorer এই মুহূর্তে ফোল্ডারটির যে আইকন দেখাচ্ছে
  (<id> = base64 করা পাথ; <ver> বদলালে QML নতুন করে পড়ে)
"""

import base64
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from app.services.folder_icon_renderer import normalize_hex, render_folder
from app.services.windows_folder import shell_icon_image


def encode_path(path: str) -> str:
    return base64.urlsafe_b64encode(path.encode("utf-8")).decode("ascii").rstrip("=")


def decode_path(token: str) -> str:
    padded = token + "=" * (-len(token) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")


def _requested(requested_size: QSize, default: int) -> int:
    return max(16, min(512, requested_size.width() if requested_size.width() > 0 else default))


def _report(size: QSize, image: QImage) -> QImage:
    try:
        size.setWidth(image.width())
        size.setHeight(image.height())
    except (AttributeError, TypeError):
        pass
    return image


class FolderIconProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        hex_color = normalize_hex("#" + image_id.split("/")[0]) or "#FFB800"
        return _report(size, render_folder(hex_color, _requested(requested_size, 128)))


class DriveIconProvider(QQuickImageProvider):
    """"image://driveicon/<RRGGBB>/<kind>" → রঙিন ড্রাইভ আইকন।"""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        from app.services.drive_icon_renderer import render_drive
        parts = image_id.split("/")
        hex_color = normalize_hex("#" + parts[0]) or "#FFB800"
        kind = parts[1] if len(parts) > 1 else "ssd"
        return _report(size, render_drive(hex_color, kind, _requested(requested_size, 128)))


class ShellIconProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        try:
            path = decode_path(image_id.split("/")[0])
        except (ValueError, UnicodeDecodeError):
            return QImage()
        if not Path(path).exists():
            return QImage()
        return _report(size, shell_icon_image(Path(path), _requested(requested_size, 96)))
