"""রঙিন ফোল্ডার আইকন তৈরি (.ico)।

- একটি ফোল্ডারের ছবি (SVG টেমপ্লেট) নির্বাচিত রঙে আঁকা হয়।
- একই আইকনের কয়েকটি মাপ (16 → 256px) একটি .ico ফাইলে রাখা হয়, যাতে
  Explorer-এর সব View-এ (Details, Large icons, Extra large) ঝকঝকে দেখায়।
- নিজের ছবি (PNG/JPG/ICO) থেকেও আইকন বানানো যায়।

.ico ফরম্যাট: ছোট মাপগুলো ক্লাসিক 32-bit DIB, 256px PNG — Windows Vista থেকে
সব Windows এভাবেই আইকন রাখে।
"""

import struct
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter
from PySide6.QtSvg import QSvgRenderer

# (key, রং) — নাম i18n.py-তে fcolor_<key>
FOLDER_COLORS: list[tuple[str, str]] = [
    ("golden", "#FFB800"),
    ("blue", "#3B82F6"),
    ("green", "#22C55E"),
    ("yellow", "#FACC15"),
    ("orange", "#FF8C00"),
    ("red", "#EF4444"),
    ("pink", "#FF4FA3"),
    ("purple", "#9B5CFF"),
    ("black", "#2D2D2D"),
    ("white", "#F4F4F5"),
]
COLOR_HEX = dict(FOLDER_COLORS)

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)

_TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
<defs>
  <linearGradient id="front" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{base}"/>
  </linearGradient>
  <linearGradient id="back" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{base}"/><stop offset="1" stop-color="{dark}"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.50"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
</defs>
<path d="M18 60 Q18 40 38 40 H96 Q105 40 111 46 L127 62 H218 Q238 62 238 82 V198 Q238 218 218 218 H38 Q18 218 18 198 Z"
      fill="url(#back)" stroke="{outline}" stroke-opacity="0.6" stroke-width="4"/>
<rect x="36" y="74" width="184" height="80" rx="8" fill="#FFFFFF" fill-opacity="0.95"/>
<rect x="46" y="86" width="164" height="68" rx="6" fill="#ECECEC"/>
<path d="M18 112 Q18 94 36 94 H220 Q238 94 238 112 V198 Q238 218 218 218 H38 Q18 218 18 198 Z"
      fill="url(#front)" stroke="{outline}" stroke-opacity="0.6" stroke-width="4"/>
<path d="M22 112 Q22 98 36 98 H220 Q234 98 234 112 V146 H22 Z" fill="url(#sheen)"/>
</svg>"""


def _mix(a: QColor, b: QColor, t: float) -> QColor:
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
    )


def normalize_hex(color: str) -> str | None:
    c = QColor(color)
    return c.name(QColor.NameFormat.HexRgb).upper() if c.isValid() else None


def folder_svg(hex_color: str) -> bytes:
    base = QColor(hex_color)
    white, black = QColor("#FFFFFF"), QColor("#000000")
    shades = {
        "base": base,
        "light": _mix(base, white, 0.35),
        "dark": _mix(base, black, 0.30),
        "outline": _mix(base, black, 0.50),
    }
    svg = _TEMPLATE
    for key, c in shades.items():
        svg = svg.replace("{" + key + "}", c.name())
    return svg.encode()


def render_folder(hex_color: str, size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(folder_svg(hex_color)))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image


def fit_image(source: QImage, size: int) -> QImage:
    """যেকোনো ছবিকে বর্গাকার আইকনের মধ্যে (অনুপাত ঠিক রেখে) বসানো।"""
    canvas = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    scaled = source.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
    painter = QPainter(canvas)
    painter.drawImage((size - scaled.width()) // 2, (size - scaled.height()) // 2, scaled)
    painter.end()
    return canvas


# ---------------- .ico লেখা ----------------

def _png_bytes(image: QImage) -> bytes:
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buf, "PNG")
    buf.close()
    return bytes(data.data())


def _dib_bytes(image: QImage) -> bytes:
    """32-bit BGRA, নিচ থেকে উপরে সারি + খালি AND-mask (স্বচ্ছতা alpha দিয়ে)।"""
    img = image.convertToFormat(QImage.Format.Format_ARGB32)   # little-endian মেমরিতে BGRA
    w, h = img.width(), img.height()
    stride = img.bytesPerLine()
    raw = bytes(img.constBits())[: stride * h]
    rows = [raw[y * stride: y * stride + w * 4] for y in range(h)]
    pixels = b"".join(reversed(rows))
    mask_row = ((w + 31) // 32) * 4
    mask = b"\x00" * (mask_row * h)
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(pixels) + len(mask), 0, 0, 0, 0)
    return header + pixels + mask


def build_ico(images: list[QImage]) -> bytes:
    entries = []
    for img in sorted(images, key=lambda i: i.width()):
        payload = _png_bytes(img) if img.width() >= 256 else _dib_bytes(img)
        entries.append((img.width(), img.height(), payload))
    offset = 6 + 16 * len(entries)
    directory, blobs = b"", b""
    for w, h, payload in entries:
        directory += struct.pack("<BBBBHHII", w % 256, h % 256, 0, 0, 1, 32, len(payload), offset + len(blobs))
        blobs += payload
    return struct.pack("<HHH", 0, 1, len(entries)) + directory + blobs


@lru_cache(maxsize=32)
def folder_ico_bytes(hex_color: str) -> bytes:
    return build_ico([render_folder(hex_color, s) for s in ICO_SIZES])


def image_ico_bytes(path: Path) -> bytes | None:
    """নিজের ছবি থেকে আইকন। .ico হলে যাচাই করে হুবহু ব্যবহার।"""
    path = Path(path)
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)
    reader.setAutoTransform(True)
    if bytes(reader.format().data()).lower() == b"ico":
        return path.read_bytes() if not reader.read().isNull() else None
    source = reader.read()
    if source.isNull():
        return None
    return build_ico([fit_image(source, s) for s in ICO_SIZES])
