"""ThemeController — QML-এ 'Themes' নামে পাওয়া যায়।

- palette: এই মুহূর্তে অ্যাপে যে রংগুলো দেখা যাচ্ছে (প্রিভিউ/এডিট চলাকালীন সেগুলোর রং)
- look: Appearance (কার্ডের স্বচ্ছতা, কোণা, গ্লো, অ্যানিমেশনের গতি, ব্লার)
- প্রিভিউ: থিম প্রয়োগের আগে পুরো অ্যাপে দেখে নেওয়া; "বাতিল" করলে আগের থিম ফিরে আসে
- কাস্টম থিম: যেকোনো থিম থেকে কপি করে রং বদলানো, সংরক্ষণ, মুছে ফেলা
- Import / Export: .json ফাইল দিয়ে থিম শেয়ার
"""

import logging
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from app.controllers.app_controller import AppController
from app.services.folder_icon_renderer import normalize_hex
from app.services.settings_service import SettingsService
from app.services.theme_service import (
    BUILTIN_IDS, DEFAULT_APPEARANCE, ROLES, ThemeService, clamp_appearance, resolve,
)

log = logging.getLogger(__name__)


def _to_path(url) -> Path | None:
    if isinstance(url, QUrl):
        local = url.toLocalFile()
    else:
        text = str(url)
        local = QUrl(text).toLocalFile() if text.startswith("file:") else text
    return Path(local) if local else None


class ThemeController(QObject):
    paletteChanged = Signal()
    lookChanged = Signal()
    themesChanged = Signal()
    stateChanged = Signal()
    accentChanged = Signal(str)            # উইন্ডোর বর্ডার ও Tray মেনুর রং মেলাতে
    notify = Signal(str, "QVariantList")

    def __init__(self, service: ThemeService, settings: SettingsService, app_ctrl: AppController,
                 parent: QObject | None = None):
        super().__init__(parent)
        self._svc = service
        self._settings = settings
        self._app = app_ctrl
        active = settings.get("current_theme")
        self._active = active if service.get(active) else "golden_glass"
        self._preview = ""
        self._draft: dict | None = None
        self._look = clamp_appearance(settings.get("appearance"))
        self._last_accent = ""
        app_ctrl.darkModeChanged.connect(self._palette_changed)
        app_ctrl.languageChanged.connect(self.themesChanged)
        app_ctrl.languageChanged.connect(self.stateChanged)

    # ================= সহায়ক =================
    def _name(self, theme: dict | None) -> str:
        if not theme:
            return ""
        if theme.get("builtin"):
            return self._app.strings.get(f"theme_{theme['id']}", theme["id"])
        return theme["name"]

    @staticmethod
    def _forces_mode(theme: dict) -> bool:
        return bool(theme.get("force_mode")) or not theme.get("builtin")

    def _effective(self) -> tuple[dict, bool]:
        """এখন যে থিম দেখানো হবে এবং কোন মোডে।"""
        if self._draft is not None:
            return self._draft, self._draft["mode"] == "dark"
        if self._preview:
            theme = self._svc.get(self._preview)
            if theme:
                dark = theme["mode"] == "dark" if self._forces_mode(theme) else self._app.darkMode
                return theme, dark
        theme = self._svc.get(self._active) or self._svc.get("golden_glass")
        return theme, self._app.darkMode

    def _palette_changed(self) -> None:
        self.paletteChanged.emit()
        self.themesChanged.emit()   # গ্যালারির ছোট প্রিভিউগুলোও বর্তমান মোডে
        accent = self.palette["accent"]
        if accent != self._last_accent:
            self._last_accent = accent
            self.accentChanged.emit(accent)

    # ================= Property =================
    @Property("QVariantMap", notify=paletteChanged)
    def palette(self):
        theme, dark = self._effective()
        return resolve(theme, dark, self._look)

    @Property("QVariantMap", notify=lookChanged)
    def look(self):
        return dict(self._look)

    @Property("QVariantList", notify=themesChanged)
    def themes(self):
        result = []
        for t in self._svc.all_themes():
            dark = t["mode"] == "dark" if self._forces_mode(t) else self._app.darkMode
            result.append({
                "id": t["id"],
                "name": self._name(t),
                "builtin": t["builtin"],
                "mode": t["mode"],
                "forceMode": self._forces_mode(t),
                "preview": resolve(t, dark, self._look),
            })
        return result

    @Property(str, notify=stateChanged)
    def activeId(self):
        return self._active

    @Property(str, notify=stateChanged)
    def activeName(self):
        return self._name(self._svc.get(self._active))

    @Property(str, notify=stateChanged)
    def previewId(self):
        return self._preview

    @Property(str, notify=stateChanged)
    def previewName(self):
        return self._name(self._svc.get(self._preview)) if self._preview else ""

    @Property(bool, notify=stateChanged)
    def editing(self):
        return self._draft is not None

    @Property("QVariantMap", notify=stateChanged)
    def draft(self):
        return dict(self._draft, colors=dict(self._draft["colors"])) if self._draft else {}

    @Property("QVariantList", constant=True)
    def roles(self):
        return list(ROLES)

    # ================= প্রিভিউ ও প্রয়োগ =================
    @Slot(str)
    def previewTheme(self, theme_id: str):
        if self._draft is not None or not self._svc.get(theme_id):
            return
        self._preview = "" if theme_id == self._active else theme_id
        self.stateChanged.emit()
        self._palette_changed()

    @Slot()
    def cancelPreview(self):
        if self._preview:
            self._preview = ""
            self.stateChanged.emit()
            self._palette_changed()

    @Slot(str)
    def applyTheme(self, theme_id: str):
        theme = self._svc.get(theme_id)
        if theme is None:
            return
        self._active = theme_id
        self._preview = ""
        self._settings.set("current_theme", theme_id)
        if self._forces_mode(theme):
            self._app.setProperty("darkMode", theme["mode"] == "dark")
        self.stateChanged.emit()
        self._palette_changed()
        self.notify.emit("th_n_applied", [self._name(theme)])

    @Slot()
    def applyPreview(self):
        if self._preview:
            self.applyTheme(self._preview)

    # ================= কাস্টম থিম এডিটর =================
    @Slot(str)
    def startCustom(self, base_id: str):
        """যেকোনো থিম কপি করে নতুন কাস্টম থিম (এখনও সংরক্ষিত নয়)।"""
        base = self._svc.get(base_id) or self._svc.get("golden_glass")
        names = [self._name(t) for t in self._svc.all_themes()]
        name = self._svc.unique_name(f"{self._name(base)} {self._app.strings['th_custom_suffix']}", names)
        dark = base["mode"] == "dark" if self._forces_mode(base) else self._app.darkMode
        colors = dict(base["colors"])
        if dark != (base["mode"] == "dark"):
            from app.services.theme_service import derive_variant
            colors = derive_variant(colors, dark)
            colors.update(base.get("variant", {}).get("dark" if dark else "light", {}))
        self._draft = {"id": None, "name": name, "mode": "dark" if dark else "light", "colors": colors}
        self._preview = ""
        self.stateChanged.emit()
        self._palette_changed()

    @Slot(str)
    def editTheme(self, theme_id: str):
        theme = self._svc.get(theme_id)
        if theme is None or theme.get("builtin"):
            return
        self._draft = {"id": theme_id, "name": theme["name"], "mode": theme["mode"], "colors": dict(theme["colors"])}
        self._preview = ""
        self.stateChanged.emit()
        self._palette_changed()

    @Slot(str, str)
    def setDraftColor(self, role: str, hex_color: str):
        hex_color = normalize_hex(hex_color)
        if self._draft is None or role not in ROLES or not hex_color:
            return
        self._draft["colors"][role] = hex_color
        self.stateChanged.emit()
        self._palette_changed()

    @Slot(str)
    def setDraftName(self, name: str):
        if self._draft is not None:
            self._draft["name"] = name[:40]
            self.stateChanged.emit()

    @Slot(str)
    def setDraftMode(self, mode: str):
        if self._draft is None or mode not in ("dark", "light") or mode == self._draft["mode"]:
            return
        from app.services.theme_service import derive_variant
        self._draft["colors"] = derive_variant(self._draft["colors"], mode == "dark")
        self._draft["mode"] = mode
        self.stateChanged.emit()
        self._palette_changed()

    @Slot()
    def saveDraft(self):
        if self._draft is None:
            return
        d = self._draft
        theme_id = self._svc.save_custom(d["id"], d["name"], d["mode"], d["colors"])
        self._draft = None
        self.themesChanged.emit()
        self.applyTheme(theme_id)

    @Slot()
    def cancelDraft(self):
        if self._draft is not None:
            self._draft = None
            self.stateChanged.emit()
            self._palette_changed()

    @Slot(str)
    def deleteTheme(self, theme_id: str):
        theme = self._svc.get(theme_id)
        if theme is None or theme_id in BUILTIN_IDS:
            return
        name = self._name(theme)
        self._svc.delete_custom(theme_id)
        if self._active == theme_id:
            self._active = "golden_glass"
            self._settings.set("current_theme", self._active)
        if self._preview == theme_id:
            self._preview = ""
        self.themesChanged.emit()
        self.stateChanged.emit()
        self._palette_changed()
        self.notify.emit("th_n_deleted", [name])

    # ================= Import / Export =================
    @Slot(str, "QVariant")
    def exportTheme(self, theme_id: str, url):
        theme = self._svc.get(theme_id)
        path = _to_path(url)
        if theme is None or path is None:
            return
        if path.suffix.lower() != ".json":
            path = path.with_suffix(".json")
        try:
            path.write_text(self._svc.export_json(theme, self._name(theme)), encoding="utf-8")
        except OSError as exc:
            log.warning("থিম Export ব্যর্থ: %s", exc)
            self.notify.emit("th_err_write", [])
            return
        self.notify.emit("th_n_exported", [path.name])

    @Slot("QVariant")
    def importTheme(self, url):
        path = _to_path(url)
        try:
            data = self._svc.parse_import(path) if path else None
        except ValueError as exc:
            self.notify.emit(str(exc), [])
            return
        if data is None:
            return
        names = [self._name(t) for t in self._svc.all_themes()]
        name = self._svc.unique_name(data["name"], names)
        theme_id = self._svc.save_custom(None, name, data["mode"], data["colors"])
        self.themesChanged.emit()
        self.notify.emit("th_n_imported", [name])
        self.previewTheme(theme_id)

    # ================= Appearance =================
    @Slot(str, "QVariant")
    def setAppearance(self, key: str, value):
        if key not in DEFAULT_APPEARANCE:
            return
        updated = dict(self._look)
        updated[key] = value
        self._look = clamp_appearance(updated)
        self._settings.set("appearance", self._look)
        self.lookChanged.emit()
        self._palette_changed()

    @Slot()
    def resetAppearance(self):
        self._look = dict(DEFAULT_APPEARANCE)
        self._settings.set("appearance", self._look)
        self.lookChanged.emit()
        self._palette_changed()
        self.notify.emit("ap_n_reset", [])

    # ================= Windows =================
    @Slot()
    def openWindowsColorSettings(self):
        """Windows-এর নিজস্ব রঙের সেটিংস (Taskbar/Start-এর রং সেখান থেকেই বদলায়)।"""
        QDesktopServices.openUrl(QUrl("ms-settings:colors"))
