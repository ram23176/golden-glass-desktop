"""রঙিন 3D ড্রাইভ আইকন — অ্যাপের কার্ডে প্রিভিউ এবং File Explorer-এর .ico দুটোতেই।

ধরন অনুযায়ী আকৃতি: সাধারণ ড্রাইভ (SSD/HDD), USB স্টিক, CD/DVD।
"""

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

from app.services.folder_icon_renderer import ICO_SIZES, _mix, build_ico

_DEFS = """<defs>
  <linearGradient id="top" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{base}"/>
  </linearGradient>
  <linearGradient id="body" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#5B5466"/><stop offset="1" stop-color="#2A2433"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.55"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
</defs>"""

# সাধারণ ড্রাইভ: রঙিন উপরের তল + ধূসর সামনের অংশ + আলো (LED)
_DRIVE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">""" + _DEFS + """
<path d="M58 70 H198 Q210 70 216 80 L240 130 H16 L40 80 Q46 70 58 70 Z" fill="url(#top)" stroke="{outline}" stroke-width="4"/>
<path d="M62 78 H194 L210 108 H46 Z" fill="url(#sheen)"/>
<rect x="16" y="128" width="224" height="68" rx="16" fill="url(#body)" stroke="#1C1824" stroke-width="4"/>
<rect x="34" y="154" width="120" height="14" rx="7" fill="{base}"/>
<rect x="34" y="154" width="120" height="6" rx="3" fill="#FFFFFF" fill-opacity="0.35"/>
<circle cx="208" cy="161" r="10" fill="{base}"/>
<circle cx="205" cy="158" r="4" fill="#FFFFFF" fill-opacity="0.8"/>
</svg>"""

# USB স্টিক
_USB = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">""" + _DEFS + """
<rect x="96" y="20" width="64" height="58" rx="6" fill="#C9CBD3" stroke="#6B6F7A" stroke-width="4"/>
<rect x="110" y="36" width="12" height="12" fill="#6B6F7A"/><rect x="134" y="36" width="12" height="12" fill="#6B6F7A"/>
<rect x="74" y="74" width="108" height="162" rx="22" fill="url(#top)" stroke="{outline}" stroke-width="4"/>
<rect x="84" y="84" width="40" height="140" rx="16" fill="url(#sheen)"/>
<circle cx="128" cy="196" r="12" fill="#FFFFFF" fill-opacity="0.85"/>
</svg>"""

# CD/DVD
_DISC = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">""" + _DEFS + """
<circle cx="128" cy="128" r="108" fill="url(#top)" stroke="{outline}" stroke-width="4"/>
<path d="M60 70 A90 90 0 0 1 150 40 L140 80 A50 50 0 0 0 96 96 Z" fill="#FFFFFF" fill-opacity="0.45"/>
<circle cx="128" cy="128" r="34" fill="#E9E9EF" stroke="{outline}" stroke-width="4"/>
<circle cx="128" cy="128" r="14" fill="#2A2433"/>
</svg>"""


def _template(kind: str) -> str:
    if kind in ("usb", "removable"):
        return _USB
    if kind == "cdrom":
        return _DISC
    return _DRIVE


def drive_svg(hex_color: str, kind: str) -> bytes:
    base = QColor(hex_color)
    svg = _template(kind)
    for key, c in {
        "base": base,
        "light": _mix(base, QColor("#FFFFFF"), 0.40),
        "outline": _mix(base, QColor("#000000"), 0.45),
    }.items():
        svg = svg.replace("{" + key + "}", c.name())
    return svg.encode()


def render_drive(hex_color: str, kind: str, size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(drive_svg(hex_color, kind))).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image


@lru_cache(maxsize=64)
def drive_ico_bytes(hex_color: str, kind: str) -> bytes:
    return build_ico([render_drive(hex_color, kind, s) for s in ICO_SIZES])
