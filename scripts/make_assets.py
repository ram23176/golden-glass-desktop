"""Build-এর জন্য ছবি ও তথ্য তৈরি (build.ps1 নিজেই চালায়)।

তৈরি হয়:
  assets/images/logo.ico                 — EXE, Installer ও Uninstall-এর আইকন (16–256px)
  installer/images/wizard-*.bmp          — Installer-এর বাঁ পাশের সোনালি ব্যানার (বিভিন্ন স্ক্রিন স্কেলিং)
  installer/images/small-*.bmp           — Installer-এর ওপরের ছোট লোগো
  installer/images/splash.bmp            — Installer চালুর Splash Screen
  scripts/version_info.txt               — EXE-এর Properties → Details-এ ভার্সন/প্রকাশক
চালানো:  .\\.venv\\Scripts\\python.exe scripts\\make_assets.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QByteArray, QPointF, QRectF, Qt          # noqa: E402
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPen, QRadialGradient)
from PySide6.QtSvg import QSvgRenderer                                # noqa: E402

from app.core import app_info                                          # noqa: E402
from app.services.folder_icon_renderer import ICO_SIZES, build_ico     # noqa: E402

LOGO_SVG = ROOT / "assets" / "images" / "logo.svg"
OUT_IMAGES = ROOT / "installer" / "images"

# Inno Setup-এর পরামর্শ অনুযায়ী মাপ (100% থেকে 250% স্কেলিং)
WIZARD_SIZES = [(164, 314), (192, 386), (246, 459), (273, 556), (328, 604), (355, 700), (410, 797)]
SMALL_SIZES = [(55, 55), (64, 68), (83, 80), (92, 97), (110, 106), (119, 123), (138, 140)]


def render_logo(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(QByteArray(LOGO_SVG.read_bytes())).render(p, QRectF(0, 0, size, size))
    p.end()
    return img


def golden_background(w: int, h: int) -> QImage:
    img = QImage(w, h, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    bg = QLinearGradient(0, 0, w * 0.3, h)
    bg.setColorAt(0.0, QColor("#2A1640"))
    bg.setColorAt(0.55, QColor("#14101F"))
    bg.setColorAt(1.0, QColor("#4A2410"))
    p.fillRect(0, 0, w, h, bg)
    for cx, cy, r, color in ((w * 0.85, h * 0.12, max(w, h) * 0.55, "#55FFB800"),
                             (w * 0.1, h * 0.95, max(w, h) * 0.6, "#40FF8C00")):
        glow = QRadialGradient(QPointF(cx, cy), r)
        glow.setColorAt(0.0, QColor(color))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, 0, w, h, glow)
    p.end()
    return img


def draw_text(p: QPainter, rect: QRectF, text: str, px: float, color: str, bold=True, align=Qt.AlignmentFlag.AlignHCenter):
    f = QFont()
    f.setFamilies(["Segoe UI", "Nirmala UI"])
    f.setPixelSize(max(8, round(px)))
    f.setBold(bold)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(rect, int(align | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap), text)


def make_wizard(w: int, h: int) -> QImage:
    img = golden_background(w, h)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    logo = int(w * 0.52)
    p.drawImage(QPointF((w - logo) / 2, h * 0.16), render_logo(logo))
    y = h * 0.16 + logo + h * 0.04
    draw_text(p, QRectF(0, y, w, h * 0.1), "Golden Glass", w * 0.135, "#FFF7E8")
    draw_text(p, QRectF(0, y + w * 0.17, w, h * 0.1), "Desktop", w * 0.11, "#FFC21A")
    p.setPen(QPen(QColor("#FFB800"), max(1, w / 160)))
    p.drawLine(QPointF(w * 0.25, y + w * 0.36), QPointF(w * 0.75, y + w * 0.36))
    draw_text(p, QRectF(w * 0.08, y + w * 0.41, w * 0.84, h * 0.2),
              f"v{app_info.APP_VERSION} · {app_info.APP_EDITION}", w * 0.07, "#CDBBA5", bold=False)
    p.end()
    return img


def make_small(w: int, h: int) -> QImage:
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("#FFFFFF"))          # Inno-র ওপরের সাদা পট্টির সঙ্গে মিল
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = int(min(w, h) * 0.92)
    p.drawImage(QPointF((w - s) / 2, (h - s) / 2), render_logo(s))
    p.end()
    return img


def make_splash(w: int = 560, h: int = 320) -> QImage:
    img = golden_background(w, h)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#FFB800"), 3))
    p.drawRoundedRect(QRectF(1.5, 1.5, w - 3, h - 3), 18, 18)
    logo = 128
    p.drawImage(QPointF(48, (h - logo) / 2 - 10), render_logo(logo))
    x = 48 + logo + 30
    draw_text(p, QRectF(x, h * 0.26, w - x - 20, 50), "Golden Glass", 40, "#FFF7E8",
              align=Qt.AlignmentFlag.AlignLeft)
    draw_text(p, QRectF(x, h * 0.26 + 50, w - x - 20, 40), "Desktop", 32, "#FFC21A",
              align=Qt.AlignmentFlag.AlignLeft)
    draw_text(p, QRectF(x, h * 0.26 + 100, w - x - 20, 40), "Windows Desktop Customization Suite", 15,
              "#CDBBA5", bold=False, align=Qt.AlignmentFlag.AlignLeft)
    draw_text(p, QRectF(0, h - 44, w, 30), f"v{app_info.APP_VERSION} · {app_info.APP_EDITION}", 13,
              "#CDBBA5", bold=False)
    p.end()
    return img


def save_bmp(img: QImage, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    assert img.convertToFormat(QImage.Format.Format_RGB888).save(str(path), "BMP"), path


def version_info() -> str:
    major, minor, patch = (int(x) for x in app_info.APP_VERSION.split("."))
    v = f"{major}, {minor}, {patch}, 0"
    return f"""# PyInstaller-এর জন্য EXE-এর ভার্সন তথ্য — scripts/make_assets.py স্বয়ংক্রিয়ভাবে তৈরি করে
VSVersionInfo(
  ffi=FixedFileInfo(filevers=({v}), prodvers=({v}), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', '{app_info.PUBLISHER}'),
      StringStruct('FileDescription', '{app_info.APP_NAME}'),
      StringStruct('FileVersion', '{app_info.APP_VERSION}'),
      StringStruct('InternalName', 'GoldenGlass'),
      StringStruct('LegalCopyright', 'Free software - {app_info.PUBLISHER}'),
      StringStruct('OriginalFilename', 'GoldenGlass.exe'),
      StringStruct('ProductName', '{app_info.APP_NAME}'),
      StringStruct('ProductVersion', '{app_info.APP_VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def main() -> None:
    _app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    _app.setApplicationName("make_assets")

    ico = ROOT / "assets" / "images" / "logo.ico"
    ico.write_bytes(build_ico([render_logo(s) for s in ICO_SIZES]))
    for w, h in WIZARD_SIZES:
        save_bmp(make_wizard(w, h), OUT_IMAGES / f"wizard-{w}x{h}.bmp")
    for w, h in SMALL_SIZES:
        save_bmp(make_small(w, h), OUT_IMAGES / f"small-{w}x{h}.bmp")
    save_bmp(make_splash(), OUT_IMAGES / "splash.bmp")
    (ROOT / "scripts" / "version_info.txt").write_text(version_info(), encoding="utf-8")
    print(f"✓ আইকন ও Installer-এর ছবি তৈরি হয়েছে ({len(WIZARD_SIZES) + len(SMALL_SIZES) + 1}টি ছবি)")


if __name__ == "__main__":
    main()
