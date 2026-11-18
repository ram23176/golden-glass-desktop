"""গ্যালারির GridView-এর জন্য ওয়ালপেপারের তালিকা (Qt List Model)।

QML-এ প্রতিটি ঘরে (delegate) এই নামগুলো সরাসরি ব্যবহার করা যায়:
wallpaperId, title, category, source, width, height, resolution,
favorite, fileUrl, thumbUrl, isCurrent, fileSize
"""

from PySide6.QtCore import (
    Property, QAbstractListModel, QByteArray, QModelIndex, Qt, QUrl, Signal, Slot,
)

_ROLE_NAMES = [
    "wallpaperId", "title", "category", "source", "width", "height", "resolution",
    "favorite", "fileUrl", "thumbUrl", "isCurrent", "fileSize",
]
_FIRST_ROLE = Qt.ItemDataRole.UserRole + 1


class WallpaperListModel(QAbstractListModel):
    countChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[dict] = []
        self._current_ids: set[int] = set()
        self._roles = {_FIRST_ROLE + i: name for i, name in enumerate(_ROLE_NAMES)}

    # ---- Qt-এর প্রয়োজনীয় মেথড ----
    def roleNames(self):
        return {role: QByteArray(name.encode()) for role, name in self._roles.items()}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self._rows):
            return None
        return self._value(self._rows[index.row()], self._roles.get(role, ""))

    def _value(self, row: dict, name: str):
        if name == "wallpaperId":
            return row["id"]
        if name == "fileUrl":
            return QUrl.fromLocalFile(row["path"]).toString()
        if name == "thumbUrl":
            return f"image://thumb/{row['id']}"
        if name == "isCurrent":
            return row["id"] in self._current_ids
        if name == "fileSize":
            return row["file_size"]
        return row.get(name)

    # ---- Python থেকে আপডেট ----
    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()
        self.countChanged.emit()

    def set_current(self, ids: set[int]) -> None:
        changed = self._current_ids ^ set(ids)
        self._current_ids = set(ids)
        role = [_FIRST_ROLE + _ROLE_NAMES.index("isCurrent")]
        for i, row in enumerate(self._rows):
            if row["id"] in changed:
                idx = self.index(i)
                self.dataChanged.emit(idx, idx, role)

    def update_favorite(self, wallpaper_id: int, favorite: bool) -> None:
        role = [_FIRST_ROLE + _ROLE_NAMES.index("favorite")]
        for i, row in enumerate(self._rows):
            if row["id"] == wallpaper_id:
                row["favorite"] = favorite
                idx = self.index(i)
                self.dataChanged.emit(idx, idx, role)

    # ---- QML থেকে ব্যবহার ----
    @Property(int, notify=countChanged)
    def count(self):
        return len(self._rows)

    @Slot(int, result=int)
    def indexOf(self, wallpaper_id: int) -> int:
        for i, row in enumerate(self._rows):
            if row["id"] == wallpaper_id:
                return i
        return -1

    @Slot(int, result=int)
    def idAt(self, row: int) -> int:
        return self._rows[row]["id"] if 0 <= row < len(self._rows) else -1

    def ids(self) -> list[int]:
        return [r["id"] for r in self._rows]
