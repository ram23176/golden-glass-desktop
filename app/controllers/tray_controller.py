"""System Tray আইকন — উইন্ডো বন্ধ করলেও Auto Wallpaper Changer চালু রাখে।

মেনু: ড্যাশবোর্ড খুলুন · পরবর্তী ওয়ালপেপার · Pause/Resume · RAM পরিষ্কার · থিম · সেটিংস · সম্পূর্ণ বন্ধ (Exit)
Tray আইকন সবসময় দৃশ্যমান — কোনো লুকানো ব্যাকগ্রাউন্ড প্রসেস নেই।
Exit চাপলে টাইমারসহ পুরো অ্যাপ বন্ধ হয়।
"""

import logging

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction, QIcon, QWindow
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from app.controllers.app_controller import AppController
from app.controllers.wallpaper_controller import WallpaperController
from app.core import app_info
from app.core.paths import APP_ICON

log = logging.getLogger(__name__)

_MENU_STYLE = """
QMenu { background: #1E1628; color: #FFF7E8; border: 1px solid ACCENT;
        border-radius: 8px; padding: 6px; font-size: 10pt; }
QMenu::item { padding: 7px 26px 7px 14px; border-radius: 5px; }
QMenu::item:selected { background: ACCENT; color: ONACCENT; }
QMenu::item:disabled { color: #8A7A66; }
QMenu::separator { height: 1px; background: #4A3A2A; margin: 5px 8px; }
"""


def _menu_style(accent: str) -> str:
    from PySide6.QtGui import QColor
    c = QColor(accent)
    light = (0.2126 * c.red() + 0.7152 * c.green() + 0.0722 * c.blue()) / 255 > 0.55
    return _MENU_STYLE.replace("ONACCENT", "#1A1200" if light else "#FFFFFF").replace("ACCENT", c.name())


class TrayController(QObject):
    def __init__(self, qt_app: QApplication, app_ctrl: AppController,
                 wallpapers: WallpaperController, themes=None, cleaner=None, parent: QObject | None = None):
        super().__init__(parent)
        self._app = qt_app
        self._app_ctrl = app_ctrl
        self._wp = wallpapers
        self._themes = themes
        self._cleaner = cleaner
        self._window: QWindow | None = None
        self._hint_shown = False
        self.available = QSystemTrayIcon.isSystemTrayAvailable()
        if not self.available:
            return

        self._tray = QSystemTrayIcon(QIcon(str(APP_ICON)), self)
        self._menu = QMenu()
        self._menu.setStyleSheet(_menu_style("#FFB800"))
        self._style = _menu_style("#FFB800")

        self._act_open = QAction(self._menu)
        self._act_open.triggered.connect(self.show_window)
        self._act_next = QAction(self._menu)
        self._act_next.triggered.connect(self._wp.next)
        self._act_pause = QAction(self._menu)
        self._act_pause.triggered.connect(self._wp.togglePause)
        self._act_exit = QAction(self._menu)
        self._act_exit.triggered.connect(self._exit_from_tray)
        self._act_settings = QAction(self._menu)
        self._act_settings.triggered.connect(lambda: self._open_page("nav_settings"))
        self._theme_menu = QMenu(self._menu)        # "থিম পরিবর্তন" — প্রতিটি থিম, বর্তমানটিতে ✓
        self._act_clean_ram = QAction(self._menu)   # ফল Windows নোটিফিকেশনে (main.py)
        if cleaner is not None:
            self._act_clean_ram.triggered.connect(cleaner.cleanMemory)

        self._menu.addAction(self._act_open)
        self._menu.addSeparator()
        self._menu.addAction(self._act_next)
        self._menu.addAction(self._act_pause)
        self._menu.addSeparator()
        if cleaner is not None:
            self._menu.addAction(self._act_clean_ram)
        self._menu.addMenu(self._theme_menu)
        self._menu.addAction(self._act_settings)
        self._menu.addSeparator()
        self._menu.addAction(self._act_exit)
        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)

        app_ctrl.languageChanged.connect(self._retranslate)
        app_ctrl.hiddenToTray.connect(self._on_hidden_to_tray)
        wallpapers.stateChanged.connect(self._retranslate)
        wallpapers.settingsChanged.connect(self._retranslate)
        if themes is not None:
            themes.stateChanged.connect(self._rebuild_theme_menu)
            themes.themesChanged.connect(self._rebuild_theme_menu)
        self._retranslate()
        self._tray.show()

    def _exit_from_tray(self) -> None:
        log.info("Tray মেনু থেকে Exit")
        self._app.quit()

    def set_window(self, window: QWindow) -> None:
        self._window = window

    def set_accent(self, accent: str) -> None:
        """থিম বদলালে Tray মেনুর রংও মেলানো।"""
        if self.available:
            self._style = _menu_style(accent)
            self._menu.setStyleSheet(self._style)
            self._theme_menu.setStyleSheet(self._style)

    def _retranslate(self) -> None:
        t = self._app_ctrl.strings
        self._tray.setToolTip(f"{app_info.APP_NAME} v{app_info.APP_VERSION}")
        self._act_open.setText(t["tray_open"])
        self._act_next.setText(t["tray_next"])
        self._act_pause.setText(t["tray_resume"] if self._wp.paused else t["tray_pause"])
        self._act_pause.setEnabled(self._wp.autoEnabled)
        self._act_exit.setText(t["tray_exit"])
        self._act_settings.setText(t["tray_settings"])
        self._act_clean_ram.setText(t["tray_clean_ram"])
        self._theme_menu.setTitle(t["tray_theme"])
        self._rebuild_theme_menu()

    def _rebuild_theme_menu(self) -> None:
        if not self.available or self._themes is None:
            return
        self._theme_menu.clear()
        active = self._themes.activeId
        for theme in self._themes.themes:
            act = QAction(theme["name"], self._theme_menu)
            act.setCheckable(True)
            act.setChecked(theme["id"] == active)
            act.triggered.connect(lambda _=False, tid=theme["id"]: self._themes.applyTheme(tid))
            self._theme_menu.addAction(act)

    def _open_page(self, key: str) -> None:
        self.show_window()
        self._app_ctrl.navigateRequested.emit(key)

    def _on_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_window()

    def show_window(self) -> None:
        if self._window is None:
            return
        if self._window.visibility() == QWindow.Visibility.Minimized:
            self._window.showNormal()
        else:
            self._window.show()
        self._window.raise_()
        self._window.requestActivate()

    def _on_hidden_to_tray(self) -> None:
        # প্রতি সেশনে একবার মনে করিয়ে দেওয়া যে অ্যাপ এখনও চলছে
        if self._hint_shown or not self._app_ctrl.notificationsEnabled:
            return
        self._hint_shown = True
        t = self._app_ctrl.strings
        self._tray.showMessage(t["tray_hint_title"], t["tray_hint_body"],
                               QSystemTrayIcon.MessageIcon.Information, 5000)

    def show_info(self, text: str) -> None:
        """মূল উইন্ডো লুকানো থাকলে বার্তা Windows নোটিফিকেশনে।"""
        if self.available and self._app_ctrl.notificationsEnabled:
            self._tray.showMessage(app_info.APP_NAME, text, QSystemTrayIcon.MessageIcon.Information, 4000)

    def hide(self) -> None:
        if self.available:
            self._tray.hide()
