// 💾 ব্যাকআপ ও রিস্টোর — সব সেটিংস ও কাস্টমাইজেশন একটি .ggbackup ফাইলে।
import QtCore
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    property bool includeWallpapers: true
    readonly property var locale: Qt.locale(App.language === "bn" ? "bn_IN" : "en_US")
    function formatTime(iso) {
        var d = new Date(iso)
        return isNaN(d.getTime()) ? "" : d.toLocaleString(locale, "d MMM yyyy, hh:mm AP")
    }
    function kindColor(kind) {
        return kind === "manual" ? Theme.accent : kind === "auto" ? Theme.blue
             : kind === "safety" ? Theme.purple : Theme.green
    }

    component Bullet: RowLayout {
        property string text: ""
        Layout.fillWidth: true
        spacing: 8
        SvgIcon { Layout.alignment: Qt.AlignTop; name: "check"; size: 14; color: Theme.green }
        Text { Layout.fillWidth: true; text: parent.text; color: Theme.text; font.pixelSize: 12; wrapMode: Text.WordWrap }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Text { text: App.strings.nav_backup; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
            Text {
                Layout.fillWidth: true
                text: App.strings.bk_subtitle
                color: Theme.textMuted
                font.pixelSize: 13
                elide: Text.ElideRight
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= বাম: ব্যাকআপ ও রিস্টোর =================
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: leftCol.implicitHeight + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                ColumnLayout {
                    id: leftCol
                    width: parent.width - 8
                    spacing: 14

                    // ---- ব্যাকআপ তৈরি ----
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: createCol.implicitHeight + padding * 2
                        padding: 18
                        glowIdle: 0.45
                        ColumnLayout {
                            id: createCol
                            width: parent.width
                            spacing: 10
                            RowLayout {
                                spacing: 12
                                IconBadge { icon: "upload"; size: 42; colorA: "#14B8A6"; colorB: "#0F766E" }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text { text: App.strings.bk_create_title; color: Theme.text; font.pixelSize: 16; font.weight: Font.Bold }
                                    Text { text: App.strings.bk_create_desc; color: Theme.textMuted; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                                }
                            }
                            Bullet { text: App.strings.bk_item_settings }
                            Bullet { text: App.strings.bk_item_wallpapers }
                            Bullet { text: App.strings.bk_item_folders }
                            Bullet { text: App.strings.bk_item_widgets }
                            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text { text: App.strings.bk_include_images; color: Theme.text; font.pixelSize: 13; font.weight: Font.DemiBold }
                                    Text {
                                        text: App.strings.bk_images_info.arg(Backup.wallpaperInfo.count).arg(Backup.wallpaperInfo.sizeText)
                                        color: Theme.textMuted
                                        font.pixelSize: 11
                                    }
                                }
                                GlassSwitch { checked: root.includeWallpapers; onToggled: (v) => root.includeWallpapers = v }
                            }
                            RowLayout {
                                spacing: 10
                                GlowButton {
                                    text: App.strings.bk_create_button
                                    icon: "upload"
                                    enabled: !Backup.busy
                                    opacity: enabled ? 1 : 0.5
                                    onClicked: {
                                        var docs = StandardPaths.writableLocation(StandardPaths.DocumentsLocation)
                                        saveDialog.currentFolder = docs
                                        saveDialog.selectedFile = docs + "/" + Backup.defaultFileName
                                        saveDialog.open()
                                    }
                                }
                                BusyIndicator { running: Backup.busy; visible: running; implicitWidth: 32; implicitHeight: 32 }
                                Text { visible: Backup.busy; text: App.strings.bk_working; color: Theme.textMuted; font.pixelSize: 12 }
                            }
                        }
                    }

                    // ---- রিস্টোর ----
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: restoreCol.implicitHeight + padding * 2
                        padding: 18
                        glowColor: Theme.purple
                        ColumnLayout {
                            id: restoreCol
                            width: parent.width
                            spacing: 10
                            RowLayout {
                                spacing: 12
                                IconBadge { icon: "backup"; size: 42; colorA: "#9B5CFF"; colorB: "#6D28D9" }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text { text: App.strings.bk_restore_title; color: Theme.text; font.pixelSize: 16; font.weight: Font.Bold }
                                    Text { text: App.strings.bk_restore_desc; color: Theme.textMuted; font.pixelSize: 12; Layout.fillWidth: true; wrapMode: Text.WordWrap }
                                }
                            }
                            GlowButton {
                                text: App.strings.bk_choose_file
                                icon: "folder"
                                primary: false
                                enabled: !Backup.busy
                                onClicked: openDialog.open()
                            }
                        }
                    }

                    // ---- কী রিস্টোর হয় না ----
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: noteRow.implicitHeight + padding * 2
                        padding: 14
                        glow: false
                        RowLayout {
                            id: noteRow
                            width: parent.width
                            spacing: 10
                            SvgIcon { Layout.alignment: Qt.AlignTop; name: "info"; size: 18; color: Theme.accentText }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.bk_note
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                        }
                    }
                }
            }

            // ================= ডান: স্বয়ংক্রিয় ব্যাকআপ ও ইতিহাস =================
            Flickable {
                Layout.preferredWidth: 360
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: rightCol.implicitHeight + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                ColumnLayout {
                    id: rightCol
                    width: parent.width - 8
                    spacing: 14

                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: autoCol.implicitHeight + padding * 2
                        padding: 16
                        glowColor: Theme.blue
                        ColumnLayout {
                            id: autoCol
                            width: parent.width
                            spacing: 8
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                IconBadge { icon: "timer"; size: 34; colorA: "#38BDF8"; colorB: "#2563EB" }
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.bk_auto_title
                                    color: Theme.text
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    wrapMode: Text.WordWrap
                                }
                                GlassSwitch { checked: Backup.autoEnabled; onToggled: (v) => Backup.setAutoEnabled(v) }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.bk_auto_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                            Text {
                                visible: Backup.lastAutoAt.length > 0
                                text: App.strings.bk_auto_last.arg(root.formatTime(Backup.lastAutoAt))
                                color: Theme.accentText
                                font.pixelSize: 12
                            }
                            ChipButton {
                                icon: "folder"
                                text: App.strings.bk_open_folder
                                fontSize: 12
                                implicitHeight: 30
                                onClicked: Backup.openBackupFolder()
                            }
                        }
                    }

                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: histCol.implicitHeight + padding * 2
                        padding: 14
                        glow: false
                        ColumnLayout {
                            id: histCol
                            width: parent.width
                            spacing: 8
                            SectionHeader { icon: "clock"; text: App.strings.bk_history }
                            Text {
                                visible: Backup.history.length === 0
                                text: App.strings.bk_history_empty
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }
                            Repeater {
                                model: Backup.history
                                delegate: RowLayout {
                                    id: hrow
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 8
                                    Rectangle {
                                        width: kindText.implicitWidth + 12
                                        height: 20
                                        radius: 10
                                        color: Theme.alpha(root.kindColor(hrow.modelData.kind), 0.18)
                                        border.width: 1
                                        border.color: root.kindColor(hrow.modelData.kind)
                                        Text {
                                            id: kindText
                                            anchors.centerIn: parent
                                            text: App.strings["bk_kind_" + hrow.modelData.kind]
                                            color: root.kindColor(hrow.modelData.kind)
                                            font.pixelSize: 10
                                            font.weight: Font.Bold
                                        }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Text {
                                            Layout.fillWidth: true
                                            text: hrow.modelData.name
                                            color: hrow.modelData.exists ? Theme.text : Theme.textMuted
                                            font.pixelSize: 11
                                            elide: Text.ElideMiddle
                                        }
                                        Text {
                                            text: root.formatTime(hrow.modelData.createdAt)
                                                  + (hrow.modelData.sizeText ? "  ·  " + hrow.modelData.sizeText : "")
                                            color: Theme.textMuted
                                            font.pixelSize: 10
                                        }
                                    }
                                    ChipButton {
                                        visible: hrow.modelData.exists && hrow.modelData.kind !== "restore"
                                        text: App.strings.bk_restore_short
                                        fontSize: 10
                                        implicitHeight: 24
                                        onClicked: Backup.inspectRestore(hrow.modelData.path)
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // ================= রিস্টোর নিশ্চিতকরণ =================
    Popup {
        id: restoreConfirm
        objectName: "restoreConfirm"
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 500
        padding: 0
        modal: true
        closePolicy: Popup.CloseOnEscape
        onClosed: if (Backup.pending.fileName !== undefined) Backup.cancelRestore()
        Connections {
            target: Backup
            function onPendingChanged() {
                if (Backup.pending.fileName !== undefined) restoreConfirm.open()
                else restoreConfirm.close()
            }
        }
        Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
        background: Item {}

        contentItem: GlassCard {
            implicitHeight: rcCol.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 24
            fillColor: Theme.popupFill
            glowColor: Theme.purple
            glowIdle: 0.7
            ColumnLayout {
                id: rcCol
                width: parent.width
                spacing: 12
                RowLayout {
                    spacing: 12
                    IconBadge { icon: "backup"; size: 42; colorA: "#9B5CFF"; colorB: "#6D28D9" }
                    Text {
                        Layout.fillWidth: true
                        text: App.strings.bk_confirm_title
                        color: Theme.text
                        font.pixelSize: 18
                        font.weight: Font.Bold
                        wrapMode: Text.WordWrap
                    }
                }
                GridLayout {
                    columns: 2
                    columnSpacing: 12
                    rowSpacing: 4
                    Text { text: App.strings.bk_file; color: Theme.textMuted; font.pixelSize: 12 }
                    Text { text: Backup.pending.fileName || ""; color: Theme.text; font.pixelSize: 12; Layout.fillWidth: true; elide: Text.ElideMiddle }
                    Text { text: App.strings.bk_created; color: Theme.textMuted; font.pixelSize: 12 }
                    Text { text: root.formatTime(Backup.pending.createdAt || ""); color: Theme.text; font.pixelSize: 12 }
                    Text { text: App.strings.about_version; color: Theme.textMuted; font.pixelSize: 12 }
                    Text { text: Backup.pending.appVersion || ""; color: Theme.text; font.pixelSize: 12 }
                    Text { text: App.strings.wp_file_size; color: Theme.textMuted; font.pixelSize: 12 }
                    Text { text: Backup.pending.sizeText || ""; color: Theme.text; font.pixelSize: 12 }
                    Text { text: App.strings.bk_images; color: Theme.textMuted; font.pixelSize: 12 }
                    Text {
                        text: Backup.pending.includesWallpapers ? String(Backup.pending.wallpaperCount) : App.strings.bk_no_images
                        color: Theme.text
                        font.pixelSize: 12
                    }
                }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.bk_confirm_text
                    color: Theme.accentText
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                RowLayout {
                    spacing: 10
                    Item { Layout.fillWidth: true }
                    GlowButton { text: App.strings.btn_cancel; primary: false; onClicked: Backup.cancelRestore() }
                    GlowButton { text: App.strings.bk_restore_now; icon: "backup"; onClicked: Backup.confirmRestore() }
                }
            }
        }
    }

    FileDialog {
        id: saveDialog
        title: App.strings.bk_create_title
        fileMode: FileDialog.SaveFile
        defaultSuffix: "ggbackup"
        nameFilters: [App.strings.bk_filter + " (*.ggbackup)"]
        onAccepted: Backup.createBackup(selectedFile, root.includeWallpapers)
    }
    FileDialog {
        id: openDialog
        title: App.strings.bk_restore_title
        fileMode: FileDialog.OpenFile
        nameFilters: [App.strings.bk_filter + " (*.ggbackup)"]
        onAccepted: Backup.inspectRestore(selectedFile)
    }
}
