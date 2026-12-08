"""File Explorer-এর Right-click মেনুতে "ফোল্ডারের রং (Golden Glass)"।

Windows-এর সমর্থিত পদ্ধতি: শুধু বর্তমান ব্যবহারকারীর রেজিস্ট্রি
HKEY_CURRENT_USER\\Software\\Classes\\Directory\\shell\\GoldenGlass.FolderColor
— Administrator লাগে না, অন্য ব্যবহারকারী বা সিস্টেমে কোনো প্রভাব নেই।
বন্ধ করলে পুরো key মুছে ফেলা হয় (কিছুই অবশিষ্ট থাকে না)।

মেনুর প্রতিটি রঙে ক্লিক করলে অ্যাপটি উইন্ডো ছাড়াই চলে:
    <app> --folder-color <রং> "<ফোল্ডার>"
নোট: Windows 11-এ এটি "Show more options" (Shift+F10) মেনুতে দেখা যায়;
নতুন সংক্ষিপ্ত মেনুতে যোগ করতে MSIX প্যাকেজ লাগে, যা এই Free সংস্করণে নেই।
"""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

from app.core import paths
from app.core.paths import APP_ICON, RESOURCE_DIR, USER_DATA_DIR
from app.services.folder_icon_renderer import FOLDER_COLORS, ICO_SIZES, build_ico, folder_ico_bytes

log = logging.getLogger(__name__)

KEY_PATH = r"Software\Classes\Directory\shell\GoldenGlass.FolderColor"
SHELL_ICON_DIR = USER_DATA_DIR / "shell_icons"
IS_WINDOWS = sys.platform == "win32"


def launcher_parts() -> list[str]:
    """এই অ্যাপ চালানোর কমান্ড (EXE হলে নিজেই; ডেভেলপমেন্টে pythonw + main.py)।"""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    return [str(pythonw if pythonw.exists() else exe), str(RESOURCE_DIR / "main.py")]


def build_command(*args: str) -> str:
    parts = launcher_parts() + list(args)
    return " ".join(f'"{p}"' for p in parts) + ' "%1"'


def _logo_ico_bytes() -> bytes:
    renderer = QSvgRenderer(QByteArray(Path(APP_ICON).read_bytes()))
    images = []
    for s in ICO_SIZES:
        img = QImage(s, s, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(p, QRectF(0, 0, s, s))
        p.end()
        images.append(img)
    return build_ico(images)


def _write_menu_icons() -> dict[str, str]:
    SHELL_ICON_DIR.mkdir(parents=True, exist_ok=True)
    icons = {}
    for key, hex_color in FOLDER_COLORS:
        path = SHELL_ICON_DIR / f"{key}.ico"
        path.write_bytes(folder_ico_bytes(hex_color))
        icons[key] = str(path)
    logo = SHELL_ICON_DIR / "golden-glass.ico"
    logo.write_bytes(_logo_ico_bytes())
    icons["logo"] = str(logo)
    return icons


def is_registered() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY_PATH))
        return True
    except OSError:
        return False


def _read_value(path: str, name: str = "") -> str | None:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return winreg.QueryValueEx(key, name)[0]
    except OSError:
        return None


def is_current() -> bool:
    """রেজিস্ট্রির মেনু কি এই প্রোগ্রাম ও এই আইকন ফোল্ডারের দিকেই নির্দেশ করছে?"""
    first = FOLDER_COLORS[0][0]
    command = _read_value(f"{KEY_PATH}\\shell\\00_{first}\\command")
    logo = _read_value(KEY_PATH, "Icon")
    expected_logo = SHELL_ICON_DIR / "golden-glass.ico"
    return (command == build_command("--folder-color", first)
            and logo == str(expected_logo) and expected_logo.is_file())


def refresh(strings: dict[str, str]) -> bool:
    """মেনু চালু কিন্তু পুরনো/ভুল প্রোগ্রামের দিকে নির্দেশ করলে (যেমন অ্যাপ ইনস্টল বা সরানোর পরে)
    নতুন করে লেখে। নতুন করে লিখলে True।"""
    if not IS_WINDOWS or paths.SANDBOX or not is_registered() or is_current():
        return False
    register(strings)
    log.info("Explorer Right-click মেনুর পুরনো কমান্ড হালনাগাদ করা হয়েছে")
    return True


def _delete_tree(root, path: str) -> None:
    import winreg
    try:
        with winreg.OpenKey(root, path, 0, winreg.KEY_ALL_ACCESS) as key:
            while True:
                try:
                    child = winreg.EnumKey(key, 0)
                except OSError:
                    break
                _delete_tree(root, f"{path}\\{child}")
        winreg.DeleteKey(root, path)
    except FileNotFoundError:
        pass


def unregister() -> None:
    if IS_WINDOWS:
        import winreg
        _delete_tree(winreg.HKEY_CURRENT_USER, KEY_PATH)
        log.info("Explorer Right-click মেনু সরানো হয়েছে")


def register(strings: dict[str, str]) -> None:
    """strings = বর্তমান ভাষার লেখা (মেনুর নাম)। আগের মেনু থাকলে নতুন করে লেখে।"""
    if not IS_WINDOWS:
        raise OSError("শুধু Windows-এ সমর্থিত")
    import winreg
    unregister()
    icons = _write_menu_icons()
    hkcu = winreg.HKEY_CURRENT_USER

    with winreg.CreateKeyEx(hkcu, KEY_PATH) as root:
        winreg.SetValueEx(root, "MUIVerb", 0, winreg.REG_SZ, strings["fc_menu_title"])
        winreg.SetValueEx(root, "Icon", 0, winreg.REG_SZ, icons["logo"])
        winreg.SetValueEx(root, "SubCommands", 0, winreg.REG_SZ, "")

    def add_item(name: str, label: str, icon: str | None, args: list[str], separator: bool = False):
        with winreg.CreateKeyEx(hkcu, f"{KEY_PATH}\\shell\\{name}") as item:
            winreg.SetValueEx(item, "MUIVerb", 0, winreg.REG_SZ, label)
            if icon:
                winreg.SetValueEx(item, "Icon", 0, winreg.REG_SZ, icon)
            if separator:
                winreg.SetValueEx(item, "CommandFlags", 0, winreg.REG_DWORD, 0x20)  # উপরে বিভাজক রেখা
        with winreg.CreateKeyEx(hkcu, f"{KEY_PATH}\\shell\\{name}\\command") as cmd:
            winreg.SetValueEx(cmd, "", 0, winreg.REG_SZ, build_command(*args))

    for i, (key, _hex) in enumerate(FOLDER_COLORS):
        add_item(f"{i:02d}_{key}", strings[f"fcolor_{key}"], icons[key], ["--folder-color", key])
    add_item("90_restore", strings["fc_menu_restore"], None, ["--folder-restore"], separator=True)
    add_item("95_open", strings["fc_menu_open"], icons["logo"], ["--open-folder-color"])
    log.info("Explorer Right-click মেনু যোগ হয়েছে")
