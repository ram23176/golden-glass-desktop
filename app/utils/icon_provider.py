"""QML-এ "image://icon/<নাম>/<রং>" ঠিকানায় যেকোনো রঙের SVG আইকন দেয়।

উদাহরণ: image://icon/home/ffb800  →  assets/icons/home.svg, সোনালি রঙে।
সব SVG আইকন সাদা (#FFFFFF) রঙে আঁকা থাকে; এখানে সেই রং বদলে দেওয়া হয়।
এতে ডার্ক/লাইট মোডে একই আইকন আলাদা রঙে দেখানো যায়।
"""

import logging
import re
from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

log = logging.getLogger(__name__)

_SAFE_NAME = re.compile(r"^[a-z0-9_-]+$")   # "../" জাতীয় পাথ আটকাতে


class IconImageProvider(QQuickImageProvider):
    def __init__(self, icons_dir: Path):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._dir = Path(icons_dir)
        self._svg_cache: dict[str, bytes | None] = {}

    def _load_svg(self, name: str) -> bytes | None:
        if name not in self._svg_cache:
            data = None
            if _SAFE_NAME.match(name):
                path = self._dir / f"{name}.svg"
                if path.is_file():
                    data = path.read_bytes()
            if data is None:
                log.warning("আইকন পাওয়া যায়নি: %s", name)
            self._svg_cache[name] = data
        return self._svg_cache[name]

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:
        name, _, color_hex = image_id.partition("/")
        color = QColor("#" + color_hex) if color_hex else QColor("#FFFFFF")
        if not color.isValid():
            color = QColor("#FFFFFF")

        w = requested_size.width() if requested_size.width() > 0 else 48
        h = requested_size.height() if requested_size.height() > 0 else w

        image = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)

        svg = self._load_svg(name)
        if svg:
            svg = svg.replace(b"#FFFFFF", color.name(QColor.NameFormat.HexRgb).encode())
            renderer = QSvgRenderer(QByteArray(svg))
            painter = QPainter(image)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setOpacity(color.alphaF())
            renderer.render(painter)
            painter.end()

        try:
            size.setWidth(w)
            size.setHeight(h)
        except (AttributeError, TypeError):
            pass
        return image
