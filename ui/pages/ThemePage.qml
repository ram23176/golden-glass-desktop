// 🎨 Theme Manager — থিম গ্যালারি, প্রিভিউ, কাস্টম থিম এডিটর, Import / Export।
// (এটি শুধু Golden Glass অ্যাপের থিম — Windows-এর Taskbar/Start Menu নয়)
import QtCore
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    property string exportId: ""
    property string colorRole: ""

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // ================= শিরোনাম =================
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { text: App.strings.nav_themes; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.th_subtitle
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
            GlowButton { text: App.strings.th_import; icon: "upload"; primary: false; onClicked: importDialog.open() }
            GlowButton {
                text: App.strings.th_new
                icon: "plus"
                enabled: !Themes.editing
                opacity: enabled ? 1 : 0.5
                onClicked: Themes.startCustom(Themes.activeId)
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= থিম গ্যালারি =================
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: grid.implicitHeight + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                GridLayout {
                    id: grid
                    width: parent.width - 8
                    columns: width >= 820 ? 3 : 2
                    columnSpacing: 14
                    rowSpacing: 14

                    Repeater {
                        model: Themes.themes
                        delegate: GlassCard {
                            id: card
                            required property var modelData
                            readonly property bool isActive: Themes.activeId === modelData.id
                            readonly property bool isPreview: Themes.previewId === modelData.id
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.preferredHeight: cardCol.implicitHeight + padding * 2
                            padding: 12
                            hoverable: !Themes.editing
                            glowColor: modelData.preview.accent
                            glowIdle: isActive || isPreview ? 0.8 : 0.2
                            onClicked: if (!isActive) Themes.previewTheme(modelData.id)

                            ColumnLayout {
                                id: cardCol
                                width: parent.width
                                spacing: 8

                                ThemeMiniPreview {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 118
                                    p: card.modelData.preview
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Rectangle {
                                        width: 14; height: 14; radius: 7
                                        gradient: Gradient {
                                            GradientStop { position: 0; color: card.modelData.preview.accent }
                                            GradientStop { position: 1; color: card.modelData.preview.accent2 }
                                        }
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: card.modelData.name
                                        color: Theme.text
                                        font.pixelSize: 15
                                        font.weight: Font.Bold
                                        elide: Text.ElideRight
                                    }
                                    SvgIcon {
                                        visible: card.modelData.forceMode
                                        name: card.modelData.mode === "dark" ? "moon" : "sun"
                                        size: 15
                                        color: Theme.textMuted
                                    }
                                }

                                Flow {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    ChipButton {
                                        visible: card.isActive
                                        active: true
                                        icon: "check"
                                        text: App.strings.th_active
                                        fontSize: 11
                                        implicitHeight: 28
                                    }
                                    ChipButton {
                                        visible: !card.modelData.builtin
                                        text: App.strings.th_custom
                                        fontSize: 11
                                        implicitHeight: 28
                                        dimmed: true
                                    }
                                    ChipButton {
                                        visible: !card.isActive
                                        icon: "check"
                                        text: App.strings.th_apply
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: Themes.applyTheme(card.modelData.id)
                                    }
                                    ChipButton {
                                        visible: !card.isActive && !card.isPreview
                                        icon: "expand"
                                        text: App.strings.th_preview
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: Themes.previewTheme(card.modelData.id)
                                    }
                                    ChipButton {
                                        visible: card.modelData.builtin
                                        icon: "palette"
                                        text: App.strings.th_customize
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: Themes.startCustom(card.modelData.id)
                                    }
                                    ChipButton {
                                        visible: !card.modelData.builtin
                                        icon: "palette"
                                        text: App.strings.th_edit
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: Themes.editTheme(card.modelData.id)
                                    }
                                    ChipButton {
                                        icon: "upload"
                                        text: App.strings.th_export
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: {
                                            root.exportId = card.modelData.id
                                            var safe = card.modelData.name.replace(/[^A-Za-z0-9 _-]/g, "").trim().replace(/ +/g, "-")
                                            var docs = StandardPaths.writableLocation(StandardPaths.DocumentsLocation)
                                            exportDialog.currentFolder = docs
                                            exportDialog.selectedFile = docs + "/" + (safe.length ? safe : "theme") + ".json"
                                            exportDialog.open()
                                        }
                                    }
                                    ChipButton {
                                        visible: !card.modelData.builtin
                                        icon: "trash"
                                        text: App.strings.th_delete
                                        fontSize: 11
                                        implicitHeight: 28
                                        onClicked: {
                                            deleteDialog.themeId = card.modelData.id
                                            deleteDialog.themeName = card.modelData.name
                                            deleteDialog.open()
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ================= ডান প্যানেল =================
            Flickable {
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: rightCol.implicitHeight + 4
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                ColumnLayout {
                    id: rightCol
                    width: parent.width - 8
                    spacing: 14

                    // ---------- কাস্টম থিম এডিটর ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: editCol.implicitHeight + padding * 2
                        visible: Themes.editing
                        padding: 16
                        glowIdle: 0.7

                        ColumnLayout {
                            id: editCol
                            width: parent.width
                            spacing: 10

                            SectionHeader { icon: "palette"; text: App.strings.th_editor_title }

                            ThemeMiniPreview {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 110
                                p: Themes.palette
                            }

                            Text { text: App.strings.th_name; color: Theme.textMuted; font.pixelSize: 12 }
                            TextField {
                                id: nameField
                                Layout.fillWidth: true
                                Layout.preferredHeight: 38
                                text: Themes.draft.name || ""
                                maximumLength: 40
                                color: Theme.text
                                font.pixelSize: 14
                                leftPadding: 12
                                selectByMouse: true
                                selectionColor: Theme.accent2
                                background: Rectangle {
                                    radius: 10
                                    color: Theme.glassInput
                                    border.width: 1
                                    border.color: nameField.activeFocus ? Theme.borderHover : Theme.border
                                }
                                onTextEdited: Themes.setDraftName(text)
                            }

                            Text { text: App.strings.th_base_mode; color: Theme.textMuted; font.pixelSize: 12 }
                            Row {
                                spacing: 6
                                ChipButton {
                                    icon: "moon"
                                    text: App.strings.th_mode_dark
                                    active: Themes.draft.mode === "dark"
                                    onClicked: Themes.setDraftMode("dark")
                                }
                                ChipButton {
                                    icon: "sun"
                                    text: App.strings.th_mode_light
                                    active: Themes.draft.mode === "light"
                                    onClicked: Themes.setDraftMode("light")
                                }
                            }

                            Repeater {
                                model: Themes.roles
                                delegate: Rectangle {
                                    id: roleRow
                                    required property string modelData
                                    readonly property string hex: Themes.draft.colors ? (Themes.draft.colors[modelData] || "") : ""
                                    Layout.fillWidth: true
                                    implicitHeight: 40
                                    radius: 10
                                    color: roleHover.hovered ? Theme.glassHover : Theme.glassInput
                                    border.width: 1
                                    border.color: Theme.border
                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 10
                                        spacing: 10
                                        Rectangle {
                                            width: 26; height: 26; radius: 7
                                            color: roleRow.hex || "transparent"
                                            border.width: 2
                                            border.color: Qt.rgba(1, 1, 1, 0.55)
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: App.strings["role_" + roleRow.modelData]
                                            color: Theme.text
                                            font.pixelSize: 13
                                            elide: Text.ElideRight
                                        }
                                        Text { text: roleRow.hex; color: Theme.textMuted; font.pixelSize: 11; font.family: "Consolas" }
                                    }
                                    HoverHandler { id: roleHover; cursorShape: Qt.PointingHandCursor }
                                    TapHandler {
                                        onTapped: {
                                            root.colorRole = roleRow.modelData
                                            colorDialog.selectedColor = roleRow.hex
                                            colorDialog.open()
                                        }
                                    }
                                }
                            }

                            Text {
                                Layout.fillWidth: true
                                text: App.strings.th_editor_hint
                                color: Theme.textMuted
                                font.pixelSize: 11
                                wrapMode: Text.WordWrap
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 8
                                GlowButton {
                                    Layout.fillWidth: true
                                    text: App.strings.th_save
                                    icon: "check"
                                    fontSize: 13
                                    onClicked: Themes.saveDraft()
                                }
                                GlowButton {
                                    text: App.strings.btn_cancel
                                    primary: false
                                    fontSize: 13
                                    onClicked: Themes.cancelDraft()
                                }
                            }
                        }
                    }

                    // ---------- বর্তমান থিম ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: curCol.implicitHeight + padding * 2
                        visible: !Themes.editing
                        padding: 16
                        ColumnLayout {
                            id: curCol
                            width: parent.width
                            spacing: 10
                            SectionHeader { icon: "check"; text: App.strings.current_theme }
                            ThemeMiniPreview {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 110
                                // প্রিভিউ চলাকালীনও আসল (প্রয়োগ করা) থিমের ছবি
                                p: {
                                    var list = Themes.themes
                                    for (var i = 0; i < list.length; i++)
                                        if (list[i].id === Themes.activeId) return list[i].preview
                                    return Themes.palette
                                }
                            }
                            Text {
                                text: Themes.activeName
                                color: Theme.accentText
                                font.pixelSize: 16
                                font.weight: Font.Bold
                            }
                        }
                    }

                    // ---------- Windows-এর থিম আলাদা ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: winCol.implicitHeight + padding * 2
                        padding: 16
                        glowColor: Theme.blue
                        ColumnLayout {
                            id: winCol
                            width: parent.width
                            spacing: 10
                            RowLayout {
                                spacing: 10
                                IconBadge { icon: "monitor"; size: 34; colorA: "#38BDF8"; colorB: "#2563EB" }
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.th_windows_title
                                    color: Theme.text
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    wrapMode: Text.WordWrap
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.th_windows_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                            GlowButton {
                                Layout.fillWidth: true
                                primary: false
                                fontSize: 13
                                icon: "settings"
                                text: App.strings.th_windows_open
                                onClicked: Themes.openWindowsColorSettings()
                            }
                        }
                    }
                }
            }
        }
    }

    // ================= ডায়ালগ =================
    ColorDialog {
        id: colorDialog
        onAccepted: Themes.setDraftColor(root.colorRole, selectedColor.toString())
    }

    FileDialog {
        id: exportDialog
        title: App.strings.th_dialog_export
        fileMode: FileDialog.SaveFile
        defaultSuffix: "json"
        nameFilters: [App.strings.th_file_filter + " (*.json)"]
        onAccepted: Themes.exportTheme(root.exportId, selectedFile)
    }

    FileDialog {
        id: importDialog
        title: App.strings.th_dialog_import
        fileMode: FileDialog.OpenFile
        nameFilters: [App.strings.th_file_filter + " (*.json)"]
        onAccepted: Themes.importTheme(selectedFile)
    }

    ConfirmDialog {
        id: deleteDialog
        property string themeId: ""
        property string themeName: ""
        title: App.strings.th_confirm_delete_title
        message: App.strings.th_confirm_delete.arg(themeName)
        confirmText: App.strings.th_delete
        onConfirmed: Themes.deleteTheme(themeId)
    }
}
