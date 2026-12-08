"""Golden Glass Desktop — অ্যাপ্লিকেশনের প্রবেশদ্বার (Entry Point)।

চালানোর কমান্ড (VS Code Terminal):
    .\\.venv\\Scripts\\python.exe main.py

অন্যান্য কমান্ড (সাধারণত Explorer-এর Right-click মেনু নিজেই এগুলো চালায়):
    main.py --folder-color <রং> "<ফোল্ডার>"   উইন্ডো ছাড়া ফোল্ডারের রং বদলায়
    main.py --folder-restore "<ফোল্ডার>"      ফোল্ডারের আসল আইকন ফেরায়
    main.py --open-folder-color "<ফোল্ডার>"   অ্যাপের Folder Color পেজে ফোল্ডারটি খোলে
    main.py --unregister-shell               Right-click মেনু সরায় (Uninstaller ব্যবহার করবে)
    main.py --restore-drive-icons            File Explorer-এর সব ড্রাইভ আইকন আগের মতো করে (Uninstaller)
    main.py --startup                        Windows চালু হলে (রেজিস্ট্রির Run key এটি দিয়ে চালায়)
    main.py --quit                           চালু থাকা অ্যাপ সম্পূর্ণ বন্ধ করে (Installer/Uninstaller)
    main.py --restore-all-folders            সব রং করা ফোল্ডারের আসল আইকন ফেরায় (Uninstaller, ঐচ্ছিক)
"""

import argparse
import atexit
import logging
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QFont, QGuiApplication, QIcon, QWindow
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from app.controllers.app_controller import AppController
from app.controllers.backup_controller import BackupController
from app.controllers.cleaner_controller import CleanerController
from app.controllers.drive_controller import DriveController
from app.controllers.folder_controller import FolderController
from app.controllers.system_controller import SystemController
from app.controllers.system_monitor import SystemMonitor
from app.controllers.theme_controller import ThemeController
from app.controllers.tray_controller import TrayController
from app.controllers.wallpaper_controller import WallpaperController
from app.controllers.widget_controller import WidgetController
from app.core import app_info
from app.core.i18n import get_strings
from app.core.logger import setup_logging
from app.core.paths import (
    APP_ICON, ASSETS_DIR, BUNDLED_WALLPAPER_DIR, DATABASE_PATH, DRIVE_ICON_DIR, LOG_DIR, MAIN_QML,
    THUMBNAIL_DIR,
    UI_DIR,
    USER_WALLPAPER_DIR, ensure_user_dirs,
)
from app.core.restart import wait_for_previous_instance
from app.core.single_instance import InstanceServer, send_to_running
from app.database.connection import open_database
from app.database.migrations import run_migrations
from app.services import shell_integration
from app.services.drive_icon_service import DriveIconService
from app.services.folder_color_service import FolderColorService
from app.services.folder_icon_renderer import COLOR_HEX, folder_ico_bytes
from app.services.settings_service import SettingsService
from app.services.theme_service import ThemeService
from app.services.wallpaper_library import WallpaperLibrary
from app.services.widget_service import WidgetService
from app.utils.folder_icon_provider import DriveIconProvider, FolderIconProvider, ShellIconProvider
from app.utils.icon_provider import IconImageProvider
from app.utils.image_provider import WallpaperImageProvider
from app.utils.thumbnail_provider import ThumbnailProvider
from app.utils.window_effects import apply_window_style

log = logging.getLogger("goldenglass")


def set_windows_app_id() -> None:
    """Taskbar-এ Python-এর আইকনের বদলে আমাদের নিজস্ব আইকন দেখানোর জন্য।"""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{app_info.PUBLISHER}.{app_info.APP_ID}.{app_info.APP_VERSION}"
            )
        except (AttributeError, OSError):
            pass


def log_uncaught_exceptions(exc_type, exc, tb) -> None:
    log.critical("অপ্রত্যাশিত Error", exc_info=(exc_type, exc, tb))
    sys.__excepthook__(exc_type, exc, tb)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=app_info.APP_ID, add_help=False)
    parser.add_argument("--folder-color", nargs=2, metavar=("COLOR", "FOLDER"))
    parser.add_argument("--folder-restore", metavar="FOLDER")
    parser.add_argument("--open-folder-color", metavar="FOLDER")
    parser.add_argument("--unregister-shell", action="store_true")
    parser.add_argument("--restore-drive-icons", action="store_true")
    parser.add_argument("--startup", action="store_true")
    parser.add_argument("--restarted", action="store_true")
    parser.add_argument("--quit", action="store_true")
    parser.add_argument("--restore-all-folders", action="store_true")
    args, _unknown = parser.parse_known_args(argv[1:])   # Qt-এর নিজস্ব আর্গুমেন্ট উপেক্ষা
    return args


def show_message(title: str, text: str) -> None:
    """উইন্ডো ছাড়া চলার সময় সমস্যা হলে Windows-এর সাধারণ বার্তা বাক্স।"""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x30)   # MB_OK | MB_ICONWARNING
    else:
        print(f"{title}: {text}", file=sys.stderr)


def run_folder_cli(args: argparse.Namespace) -> int:
    """Explorer-এর Right-click মেনু থেকে: উইন্ডো না খুলে রং বসানো/ফেরানো।"""
    ensure_user_dirs()
    setup_logging()
    gui = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])    # ছবি আঁকার জন্য দরকার
    gui.setApplicationName(app_info.APP_NAME)
    db, _ = open_database(DATABASE_PATH)
    run_migrations(db)
    strings = get_strings(SettingsService(db).get("language"))
    service = FolderColorService(db)

    if args.folder_color:
        key, folder = args.folder_color
        hex_color = COLOR_HEX.get(key)
        err = service.apply(folder, key, folder_ico_bytes(hex_color), hex_color) if hex_color else "fc_err_failed"
    else:
        folder = args.folder_restore
        err = service.restore(folder)
    db.close()

    send_to_running("refresh-folders")       # অ্যাপ খোলা থাকলে তালিকা হালনাগাদ
    if err:
        show_message(app_info.APP_NAME, strings.get(err, err).replace("%1", Path(folder).name or folder))
        return 1
    return 0


class GoldenGlassApp:
    """সব অংশ (ডেটাবেস, controller, QML engine) একসঙ্গে জোড়া লাগায়।"""

    def __init__(self, argv: list[str], open_folder: str | None = None,
                 startup: bool = False, restarted: bool = False):
        ensure_user_dirs()
        setup_logging()
        sys.excepthook = log_uncaught_exceptions
        set_windows_app_id()

        # Controls-এর ডিজাইন নিজের মতো করতে "Basic" স্টাইল দরকার
        QQuickStyle.setStyle("Basic")

        self.qt_app = QApplication.instance() or QApplication(argv)
        self.engine = None

        # রিস্টার্ট হলে আগের কপি পুরোপুরি বন্ধ হওয়ার অপেক্ষা
        if restarted:
            wait_for_previous_instance()
        # অ্যাপ আগে থেকেই চালু থাকলে সেটিকেই সামনে আনা — দ্বিতীয় কপি চলবে না
        # (Windows চালুর সময় দ্বিতীয় কপি হলে কিছুই দেখানোর দরকার নেই)
        self.forwarded = send_to_running(
            f"folder:{open_folder}" if open_folder else ("ping" if startup else "show"))
        if self.forwarded:
            return

        self.qt_app.setApplicationName(app_info.APP_NAME)
        self.qt_app.setApplicationVersion(app_info.APP_VERSION)
        self.qt_app.setOrganizationName(app_info.PUBLISHER)
        self.qt_app.setWindowIcon(QIcon(str(APP_ICON)))
        # উইন্ডো বন্ধ হলেও (Tray-তে থাকলে) অ্যাপ চলবে; সম্পূর্ণ বন্ধ হয় শুধু Exit-এ
        self.qt_app.setQuitOnLastWindowClosed(False)

        # ইংরেজির জন্য Segoe UI, বাংলার জন্য Nirmala UI (দুটোই Windows-এ থাকে)
        font = QFont()
        font.setFamilies(["Segoe UI", "Nirmala UI"])
        font.setPointSize(10)
        self.qt_app.setFont(font)

        # ডেটাবেস ও সেটিংস
        # ফাইল নষ্ট হলে সরিয়ে রেখে নতুন ডেটাবেস (অ্যাপ চালু হতে ব্যর্থ হয় না)
        self.db, self.recovered_db = open_database(DATABASE_PATH)
        atexit.register(self.db.close)
        version = run_migrations(self.db)
        log.info("ডেটাবেস প্রস্তুত (schema v%s): %s", version, DATABASE_PATH)
        self.settings = SettingsService(self.db)
        self._auto_performance_mode()

        # Controllers
        self.app_controller = AppController(self.settings)
        self.themes = ThemeController(ThemeService(self.db), self.settings, self.app_controller)
        self.system_monitor = SystemMonitor()
        self.thumbnail_provider = ThumbnailProvider(THUMBNAIL_DIR)
        self.wallpaper_library = WallpaperLibrary(self.db, BUNDLED_WALLPAPER_DIR, USER_WALLPAPER_DIR)
        self.wallpapers = WallpaperController(self.wallpaper_library, self.settings, self.thumbnail_provider)
        # ওয়ালপেপার বদলালে ড্যাশবোর্ডের প্রিভিউ ও পটভূমিও বদলাবে
        self.wallpapers.wallpaperApplied.connect(self.app_controller.refreshWallpaperSoon)
        self.folders = FolderController(FolderColorService(self.db), self.settings, self.app_controller)
        self.drives = DriveController(self.db, self.settings, DriveIconService(self.db, DRIVE_ICON_DIR))

        self.widgets = WidgetController(WidgetService(self.db), self.system_monitor, self.app_controller)
        self.system = SystemController(self.settings)
        self.backup = BackupController(self.db, self.settings)
        self.cleaner = CleanerController(self.settings)
        self.tray = TrayController(self.qt_app, self.app_controller, self.wallpapers, self.themes,
                                   cleaner=self.cleaner)
        self.app_controller.set_tray_available(self.tray.available)

        # অন্য কপি (বা Explorer মেনু) থেকে আসা বার্তা শোনা
        self.instance_server = InstanceServer()
        self.instance_server.messageReceived.connect(self._on_message)
        if not self.instance_server.start():
            log.warning("Single-instance সার্ভার চালু হয়নি")

        # QML Engine
        self.engine = QQmlApplicationEngine()
        self.wallpaper_provider = WallpaperImageProvider(self.app_controller.current_wallpaper_path)
        self.engine.addImageProvider("wallpaper", self.wallpaper_provider)
        self.icon_provider = IconImageProvider(ASSETS_DIR / "icons")
        self.engine.addImageProvider("icon", self.icon_provider)
        self.engine.addImageProvider("thumb", self.thumbnail_provider)
        self.engine.addImageProvider("foldericon", FolderIconProvider())
        self.engine.addImageProvider("shellicon", ShellIconProvider())
        self.engine.addImageProvider("driveicon", DriveIconProvider())
        ctx = self.engine.rootContext()
        ctx.setContextProperty("App", self.app_controller)
        ctx.setContextProperty("SystemMonitor", self.system_monitor)
        ctx.setContextProperty("Wallpapers", self.wallpapers)
        ctx.setContextProperty("Folders", self.folders)
        ctx.setContextProperty("Drives", self.drives)
        ctx.setContextProperty("Themes", self.themes)
        ctx.setContextProperty("Widgets", self.widgets)
        ctx.setContextProperty("System", self.system)
        ctx.setContextProperty("Backup", self.backup)
        ctx.setContextProperty("Cleaner", self.cleaner)
        self.engine.load(QUrl.fromLocalFile(str(MAIN_QML)))

        if self.ok():
            window = self.engine.rootObjects()[0]
            self.tray.set_window(window)
            # Tray-তে লুকালে আঁকার সব সম্পদ (GPU texture, scene graph) ছেড়ে দেওয়া — কম RAM
            window.setPersistentGraphics(False)
            window.setPersistentSceneGraph(False)
            window.visibilityChanged.connect(
                lambda v: window.releaseResources() if v == QWindow.Visibility.Hidden else None)
            # থিমের রং অনুযায়ী Windows 11-এর উইন্ডো বর্ডার ও Tray মেনু
            accent = self.themes.palette["accent"]
            apply_window_style(int(window.winId()), accent)
            self.tray.set_accent(accent)
            self.themes.accentChanged.connect(lambda c: apply_window_style(int(window.winId()), c))
            self.themes.accentChanged.connect(self.tray.set_accent)
            self.main_window = window

            # ডেস্কটপ উইজেট (আলাদা স্বচ্ছ উইন্ডো) — মূল উইন্ডোর পরে লোড
            self.engine.load(QUrl.fromLocalFile(str(UI_DIR / "qml" / "DesktopWidgets.qml")))
            self.widgets.settingsRequested.connect(self._open_widget_settings)
            self.widgets.notify.connect(self._background_notice)
            self.cleaner.notify.connect(self._background_notice)     # Tray থেকে RAM পরিষ্কারের ফল
            self.drives.notify.connect(
                lambda key, args: self._background_notice(key, args) if key == "dr_n_new_drive" else None)

            # Windows-এর সঙ্গে চালু হলে (এবং সেটিং চালু থাকলে) শুধু Tray-তে থাকা
            if startup and self.app_controller.startMinimized and self.tray.available:
                log.info("Windows-এর সঙ্গে চালু — Tray-তে")
            else:
                window.show()

            # রিস্টোর / Restore Default-এর পরে বার্তা
            notice = self.settings.get("pending_notice")
            if notice:
                self.settings.set("pending_notice", None)
                QTimer.singleShot(1500, lambda: self.backup.notify.emit(notice, []))
            if self.recovered_db is not None:
                moved = self.recovered_db.name
                QTimer.singleShot(2000, lambda: self.backup.notify.emit("db_n_recovered", [moved]))
                self.tray.show_info(self.app_controller.strings["db_n_recovered"].replace("%1", moved))
            if open_folder:
                self._on_message(f"folder:{open_folder}")

        self.qt_app.aboutToQuit.connect(self._shutdown)

    def ok(self) -> bool:
        return self.engine is not None and bool(self.engine.rootObjects())

    def _on_message(self, message: str) -> None:
        if message == "ping":
            return          # শুধু "চালু আছে কি না" জানার জন্য
        if message == "quit":
            log.info("বাইরে থেকে বন্ধ করার অনুরোধ (--quit)")
            self.qt_app.quit()
            return
        if message == "refresh-folders":
            self.folders.refresh()
        elif message.startswith("folder:"):
            self.tray.show_window()
            self.app_controller.navigateRequested.emit("nav_folder_color")
            self.folders.addFolders([message[len("folder:"):]])
        else:  # "show"
            self.tray.show_window()

    def _auto_performance_mode(self) -> None:
        """প্রথমবার চালুর সময়: কম ক্ষমতার কম্পিউটারে (RAM < 6 GB বা ≤ 4 কোর) পারফরম্যান্স মোড চালু।
        ব্যবহারকারী পরে সেটিংস থেকে বন্ধ করতে পারেন — তখন আর বদলানো হয় না।"""
        if self.settings.has("performance_mode"):
            return
        import psutil
        ram_gb = psutil.virtual_memory().total / 1024 ** 3
        cores = psutil.cpu_count(logical=True) or 1
        low_end = ram_gb < 6 or cores <= 4
        self.settings.set("performance_mode", low_end)
        log.info("প্রথমবার চালু: RAM %.1f GB, %s কোর → পারফরম্যান্স মোড %s", ram_gb, cores, "চালু" if low_end else "বন্ধ")

    def _open_widget_settings(self, _widget_id: str) -> None:
        self.tray.show_window()
        self.app_controller.navigateRequested.emit("nav_widgets")

    def _background_notice(self, key: str, args: list) -> None:
        """উইজেট/ড্রাইভ থেকে আসা বার্তা: মূল উইন্ডো লুকানো থাকলে Windows নোটিফিকেশনে দেখানো।"""
        if self.main_window.isVisible():
            return      # দৃশ্যমান হলে Main.qml নিজেই Toast দেখায়
        text = self.app_controller.strings.get(key, key)
        for i, a in enumerate(args, start=1):
            text = text.replace(f"%{i}", str(a))
        self.tray.show_info(text)

    def _shutdown(self) -> None:
        log.info("অ্যাপ বন্ধ হচ্ছে")
        self.system_monitor.setPaused(True)
        self.tray.hide()
        # ডেটাবেস এখানে বন্ধ করা হয় না — QML-এর শেষ মুহূর্তের কোনো পড়া যেন ব্যর্থ না হয়।
        # প্রতিটি লেখা আগেই commit হয়; প্রোগ্রাম শেষে atexit সংযোগ বন্ধ করে।

    def run(self) -> int:
        if self.forwarded:
            return 0
        if not self.ok():
            log.error("QML লোড হয়নি — উপরের Error বার্তা দেখুন")
            strings = self.app_controller.strings if hasattr(self, "app_controller") else get_strings("bn")
            show_message(app_info.APP_NAME, strings["err_ui_load"].replace("%1", str(LOG_DIR / "goldenglass.log")))
            return 1
        log.info("%s v%s চালু হয়েছে", app_info.APP_NAME, app_info.APP_VERSION)
        return self.qt_app.exec()


def main() -> int:
    args = parse_args(sys.argv)
    if args.quit:
        from PySide6.QtCore import QCoreApplication
        core = QCoreApplication.instance() or QCoreApplication(sys.argv[:1])   # সংযোগের জন্য দরকার
        core.setApplicationName(app_info.APP_ID)
        return 0 if send_to_running("quit") else 1
    if args.unregister_shell:
        shell_integration.unregister()
        return 0
    if args.restore_all_folders:
        ensure_user_dirs()
        setup_logging()
        db, _ = open_database(DATABASE_PATH)
        run_migrations(db)
        ok, failed = FolderColorService(db).restore_all()
        log.info("সব ফোল্ডারের রং ফেরানো: %s সফল, %s ব্যর্থ", ok, failed)
        db.close()
        return 0 if failed == 0 else 1
    if args.restore_drive_icons:
        ensure_user_dirs()
        setup_logging()
        db, _ = open_database(DATABASE_PATH)
        run_migrations(db)
        DriveIconService(db, DRIVE_ICON_DIR).restore_all()
        db.close()
        return 0
    if args.folder_color or args.folder_restore:
        return run_folder_cli(args)
    return GoldenGlassApp(sys.argv, open_folder=args.open_folder_color,
                          startup=args.startup, restarted=args.restarted).run()


if __name__ == "__main__":
    sys.exit(main())
