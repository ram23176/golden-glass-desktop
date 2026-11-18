// 📁 Folder Color Manager
// বামে: নির্বাচিত ফোল্ডার → রং বাছাই → প্রিভিউ ও প্রয়োগ
// ডানে: রং করা ফোল্ডার (Restore), Explorer Right-click মেনু, ইতিহাস
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    property string chosenKey: "golden"
    property string chosenHex: "#FFB800"
    readonly property var firstSelected: Folders.selected.length > 0 ? Folders.selected[0] : null
    readonly property var locale: Qt.locale(App.language === "bn" ? "bn_IN" : "en_US")

    function colorName(key) { return App.strings["fcolor_" + key] || key }
    function folderIcon(hex) { return "image://foldericon/" + hex.replace("#", "") }
    function choose(key, hex) {
        chosenKey = key
        chosenHex = hex.toUpperCase()
    }
    function formatTime(iso) {
        var d = new Date(iso)
        return isNaN(d.getTime()) ? "" : d.toLocaleString(locale, "d MMM, hh:mm AP")
    }

    onVisibleChanged: if (visible) Folders.refresh()

    // ---- বারবার ব্যবহৃত ছোট অংশ ----
    component ShellIcon: Image {
        property string url: ""
        source: url
        sourceSize: Qt.size(96, 96)
        asynchronous: true
        cache: false
        smooth: true
        fillMode: Image.PreserveAspectFit
    }

    component ColorDot: Rectangle {
        property string hex: ""
        width: 12
        height: 12
        radius: 6
        color: hex.length > 0 ? hex : "transparent"
        border.width: 1
        border.color: Qt.rgba(0, 0, 0, 0.25)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // ================= শিরোনাম =================
        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { text: App.strings.nav_folder_color; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.fc_subtitle
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
            GlowButton {
                text: App.strings.fc_add_folder
                icon: "folder"
                onClicked: folderDialog.open()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= বাম অংশ =================
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 14

                Flickable {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    contentWidth: width
                    contentHeight: leftCol.implicitHeight + 4
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    ColumnLayout {
                        id: leftCol
                        width: parent.width - 8
                        spacing: 14

                        // ---------- ১. নির্বাচিত ফোল্ডার ----------
                        GlassCard {
                            Layout.fillWidth: true
                            Layout.preferredHeight: selCol.implicitHeight + padding * 2
                            padding: 16

                            ColumnLayout {
                                id: selCol
                                width: parent.width
                                spacing: 8

                                RowLayout {
                                    Layout.fillWidth: true
                                    SectionHeader { icon: "folder"; text: App.strings.fc_selected_title.arg(Folders.selectedCount) }
                                    Item { Layout.fillWidth: true }
                                    ChipButton {
                                        visible: Folders.selectedCount > 0
                                        icon: "close"
                                        text: App.strings.fc_clear
                                        fontSize: 12
                                        implicitHeight: 30
                                        onClicked: Folders.clearSelection()
                                    }
                                }

                                // খালি অবস্থা
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    Layout.topMargin: 6
                                    Layout.bottomMargin: 6
                                    visible: Folders.selectedCount === 0
                                    spacing: 6
                                    SvgIcon { Layout.alignment: Qt.AlignHCenter; name: "upload"; size: 34; color: Theme.textMuted }
                                    Text {
                                        Layout.alignment: Qt.AlignHCenter
                                        text: App.strings.fc_empty_title
                                        color: Theme.text
                                        font.pixelSize: 15
                                        font.weight: Font.Bold
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        horizontalAlignment: Text.AlignHCenter
                                        text: App.strings.fc_empty_desc
                                        color: Theme.textMuted
                                        font.pixelSize: 12
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                Repeater {
                                    model: Folders.selected
                                    delegate: Rectangle {
                                        id: row
                                        required property var modelData
                                        Layout.fillWidth: true
                                        implicitHeight: 56
                                        radius: 12
                                        color: rowHover.hovered ? Theme.glassHover : Theme.glassInput
                                        border.width: 1
                                        border.color: Theme.border

                                        RowLayout {
                                            anchors.fill: parent
                                            anchors.leftMargin: 10
                                            anchors.rightMargin: 8
                                            spacing: 10
                                            ShellIcon {
                                                Layout.preferredWidth: 40
                                                Layout.preferredHeight: 40
                                                url: row.modelData.iconUrl
                                            }
                                            ColumnLayout {
                                                Layout.fillWidth: true
                                                spacing: 0
                                                Text {
                                                    Layout.fillWidth: true
                                                    text: row.modelData.name
                                                    color: Theme.text
                                                    font.pixelSize: 14
                                                    font.weight: Font.DemiBold
                                                    elide: Text.ElideRight
                                                }
                                                Text {
                                                    Layout.fillWidth: true
                                                    text: row.modelData.exists ? row.modelData.parent : App.strings.fc_missing
                                                    color: row.modelData.exists ? Theme.textMuted : Theme.red
                                                    font.pixelSize: 11
                                                    elide: Text.ElideMiddle
                                                }
                                            }
                                            Row {
                                                spacing: 6
                                                ColorDot {
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    visible: row.modelData.customized && row.modelData.colorHex.length > 0
                                                    hex: row.modelData.colorHex
                                                }
                                                Text {
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    text: row.modelData.customized
                                                          ? root.colorName(row.modelData.colorKey)
                                                          : App.strings.fc_status_default
                                                    color: row.modelData.customized ? Theme.accentText : Theme.textMuted
                                                    font.pixelSize: 12
                                                }
                                            }
                                            HeaderIconButton {
                                                size: 32
                                                icon: "expand"
                                                tip: App.strings.fc_open
                                                onClicked: Folders.openFolder(row.modelData.path)
                                            }
                                            HeaderIconButton {
                                                size: 32
                                                icon: "close"
                                                onClicked: Folders.removeFolder(row.modelData.path)
                                            }
                                        }
                                        HoverHandler { id: rowHover }
                                    }
                                }
                            }

                            // Explorer থেকে ফোল্ডার টেনে আনা
                            DropArea {
                                id: folderDrop
                                anchors.fill: parent
                                onEntered: (drag) => {
                                    if (drag.hasUrls) drag.accept(Qt.CopyAction)
                                    else drag.accepted = false
                                }
                                onDropped: (dropEvent) => {
                                    Folders.addFolders(dropEvent.urls)
                                    dropEvent.accept(Qt.CopyAction)
                                }
                            }
                            Rectangle {
                                anchors.fill: parent
                                visible: folderDrop.containsDrag
                                radius: Theme.radius
                                color: Theme.accentSoft
                                border.width: 2
                                border.color: Theme.gold
                                Text {
                                    anchors.centerIn: parent
                                    text: App.strings.fc_drop_here
                                    color: Theme.text
                                    font.pixelSize: 16
                                    font.weight: Font.Bold
                                }
                            }
                        }

                        // ---------- ২. রং বাছাই ----------
                        GlassCard {
                            Layout.fillWidth: true
                            Layout.preferredHeight: colorCol.implicitHeight + padding * 2
                            padding: 16

                            ColumnLayout {
                                id: colorCol
                                width: parent.width
                                spacing: 12

                                SectionHeader { icon: "palette"; text: App.strings.fc_choose_color }

                                Flow {
                                    Layout.fillWidth: true
                                    spacing: 10

                                    Repeater {
                                        model: Folders.palette
                                        delegate: Rectangle {
                                            id: swatch
                                            required property var modelData
                                            readonly property bool active: root.chosenKey === modelData.key
                                            width: 96
                                            height: 88
                                            radius: 14
                                            color: active ? Theme.accentSoft : (swHover.hovered ? Theme.glassHover : Theme.glassInput)
                                            border.width: active ? 2 : 1
                                            border.color: active ? Theme.gold : Theme.border
                                            scale: Theme.animations && swHover.hovered ? 1.05 : 1.0
                                            Behavior on scale { NumberAnimation { duration: Theme.animFast } }

                                            Image {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                y: 6
                                                width: 52
                                                height: 52
                                                source: root.folderIcon(swatch.modelData.hex)
                                                sourceSize: Qt.size(104, 104)
                                            }
                                            Text {
                                                anchors { bottom: parent.bottom; bottomMargin: 7; horizontalCenter: parent.horizontalCenter }
                                                text: root.colorName(swatch.modelData.key)
                                                color: swatch.active ? Theme.accentText : Theme.text
                                                font.pixelSize: 12
                                                font.weight: swatch.active ? Font.Bold : Font.Normal
                                            }
                                            HoverHandler { id: swHover; cursorShape: Qt.PointingHandCursor }
                                            TapHandler { onTapped: root.choose(swatch.modelData.key, swatch.modelData.hex) }
                                        }
                                    }

                                    // কাস্টম রং
                                    Rectangle {
                                        id: customTile
                                        readonly property bool active: root.chosenKey === "custom"
                                        width: 96
                                        height: 88
                                        radius: 14
                                        color: active ? Theme.accentSoft : (ctHover.hovered ? Theme.glassHover : Theme.glassInput)
                                        border.width: active ? 2 : 1
                                        border.color: active ? Theme.gold : Theme.border
                                        Image {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            y: 6
                                            width: 52
                                            height: 52
                                            visible: customTile.active
                                            source: root.folderIcon(root.chosenHex)
                                            sourceSize: Qt.size(104, 104)
                                        }
                                        Rectangle {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            y: 12
                                            width: 40
                                            height: 40
                                            radius: 20
                                            visible: !customTile.active
                                            gradient: Gradient {
                                                orientation: Gradient.Horizontal
                                                GradientStop { position: 0.0; color: "#FF4FA3" }
                                                GradientStop { position: 0.5; color: "#FFB800" }
                                                GradientStop { position: 1.0; color: "#38BDF8" }
                                            }
                                            SvgIcon { anchors.centerIn: parent; name: "plus"; size: 20; color: "#FFFFFF" }
                                        }
                                        Text {
                                            anchors { bottom: parent.bottom; bottomMargin: 7; horizontalCenter: parent.horizontalCenter }
                                            text: App.strings.fc_custom_color
                                            color: customTile.active ? Theme.accentText : Theme.text
                                            font.pixelSize: 12
                                        }
                                        HoverHandler { id: ctHover; cursorShape: Qt.PointingHandCursor }
                                        TapHandler {
                                            onTapped: {
                                                colorDialog.selectedColor = root.chosenHex
                                                colorDialog.open()
                                            }
                                        }
                                    }

                                    // নিজের ছবি
                                    Rectangle {
                                        width: 96
                                        height: 88
                                        radius: 14
                                        color: imHover.hovered ? Theme.glassHover : Theme.glassInput
                                        border.width: 1
                                        border.color: Theme.border
                                        IconBadge {
                                            anchors.horizontalCenter: parent.horizontalCenter
                                            y: 12
                                            icon: "image"
                                            size: 40
                                            colorA: "#9B5CFF"
                                            colorB: "#6D28D9"
                                        }
                                        Text {
                                            anchors { bottom: parent.bottom; bottomMargin: 7; horizontalCenter: parent.horizontalCenter }
                                            text: App.strings.fc_custom_image
                                            color: Theme.text
                                            font.pixelSize: 12
                                        }
                                        HoverHandler { id: imHover; cursorShape: Qt.PointingHandCursor }
                                        TapHandler { onTapped: imageDialog.open() }
                                    }
                                }

                                // প্রিয় রং
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 10
                                    SvgIcon { name: "star-filled"; size: 16; color: Theme.accentText }
                                    Text { text: App.strings.fc_favorites; color: Theme.text; font.pixelSize: 13; font.weight: Font.DemiBold }
                                    Item { Layout.fillWidth: true }
                                    ChipButton {
                                        visible: root.chosenKey === "custom"
                                        icon: "star"
                                        text: App.strings.fc_save_favorite
                                        fontSize: 12
                                        implicitHeight: 30
                                        onClicked: Folders.addFavorite(root.chosenHex)
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: Folders.favorites.length === 0
                                    text: App.strings.fc_favorites_empty
                                    color: Theme.textMuted
                                    font.pixelSize: 12
                                    wrapMode: Text.WordWrap
                                }
                                Flow {
                                    Layout.fillWidth: true
                                    visible: Folders.favorites.length > 0
                                    spacing: 8
                                    Repeater {
                                        model: Folders.favorites
                                        delegate: Rectangle {
                                            id: fav
                                            required property string modelData
                                            readonly property bool active: root.chosenKey === "custom" && root.chosenHex === modelData.toUpperCase()
                                            width: 34
                                            height: 34
                                            radius: 17
                                            color: modelData
                                            border.width: active ? 3 : 1
                                            border.color: active ? Theme.gold : Qt.rgba(1, 1, 1, 0.4)
                                            HoverHandler { id: favHover; cursorShape: Qt.PointingHandCursor }
                                            TapHandler { onTapped: root.choose("custom", fav.modelData) }
                                            // মুছে ফেলার ছোট বাটন
                                            Rectangle {
                                                visible: favHover.hovered
                                                anchors { top: parent.top; right: parent.right; margins: -4 }
                                                width: 16
                                                height: 16
                                                radius: 8
                                                color: "#E81123"
                                                SvgIcon { anchors.centerIn: parent; name: "close"; size: 10; color: "#FFFFFF" }
                                                TapHandler { onTapped: Folders.removeFavorite(fav.modelData) }
                                            }
                                        }
                                    }
                                }
                            }
                        }

                    }
                }

                // ---------- ৩. প্রিভিউ ও প্রয়োগ ----------
                GlassCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 132
                    padding: 14
                    glowIdle: 0.45

                    RowLayout {
                        anchors.fill: parent
                        spacing: 18

                        ColumnLayout {
                            spacing: 4
                            Text { text: App.strings.fc_now; color: Theme.textMuted; font.pixelSize: 12; Layout.alignment: Qt.AlignHCenter }
                            Item {
                                Layout.preferredWidth: 72
                                Layout.preferredHeight: 72
                                ShellIcon {
                                    anchors.fill: parent
                                    visible: root.firstSelected !== null
                                    url: root.firstSelected ? root.firstSelected.iconUrl : ""
                                }
                                SvgIcon {
                                    anchors.centerIn: parent
                                    visible: root.firstSelected === null
                                    name: "folder"
                                    size: 48
                                    color: Theme.textMuted
                                }
                            }
                        }
                        SvgIcon { name: "chevron-right"; size: 30; color: Theme.accentText }
                        ColumnLayout {
                            spacing: 4
                            Text { text: App.strings.fc_after; color: Theme.accentText; font.pixelSize: 12; font.weight: Font.Bold; Layout.alignment: Qt.AlignHCenter }
                            Image {
                                Layout.preferredWidth: 72
                                Layout.preferredHeight: 72
                                source: root.folderIcon(root.chosenHex)
                                sourceSize: Qt.size(168, 168)
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Text {
                                Layout.fillWidth: true
                                text: root.colorName(root.chosenKey) + "  ·  " + root.chosenHex
                                color: Theme.text
                                font.pixelSize: 14
                                font.weight: Font.Bold
                                elide: Text.ElideRight
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                GlowButton {
                                    Layout.fillWidth: true
                                    enabled: Folders.selectedCount > 0
                                    opacity: enabled ? 1.0 : 0.5
                                    text: App.strings.fc_apply.arg(Folders.selectedCount)
                                    icon: "check"
                                    onClicked: Folders.applyColor(root.chosenKey, root.chosenHex)
                                }
                                GlowButton {
                                    visible: Folders.selectedCustomizedCount > 0
                                    primary: false
                                    fontSize: 13
                                    text: App.strings.fc_restore_selected
                                    icon: "refresh"
                                    onClicked: Folders.restoreSelected()
                                }
                            }
                        }
                    }
                }
            }

            // ================= ডান অংশ =================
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

                    // ---------- রং করা ফোল্ডার ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: custCol.implicitHeight + padding * 2
                        padding: 14

                        ColumnLayout {
                            id: custCol
                            width: parent.width
                            spacing: 8

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.fc_customized_title.arg(Folders.customized.length)
                                    color: Theme.text
                                    font.pixelSize: 15
                                    font.weight: Font.Bold
                                    elide: Text.ElideRight
                                }
                                ChipButton {
                                    visible: Folders.customized.length > 0
                                    text: App.strings.fc_restore_all
                                    icon: "refresh"
                                    fontSize: 12
                                    implicitHeight: 30
                                    onClicked: confirmRestoreAll.open()
                                }
                            }
                            Text {
                                visible: Folders.customized.length === 0
                                text: App.strings.fc_customized_empty
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }
                            Repeater {
                                model: Folders.customized
                                delegate: RowLayout {
                                    id: crow
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 8
                                    ShellIcon {
                                        Layout.preferredWidth: 30
                                        Layout.preferredHeight: 30
                                        url: crow.modelData.iconUrl
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Text {
                                            Layout.fillWidth: true
                                            text: crow.modelData.name
                                            color: crow.modelData.exists ? Theme.text : Theme.textMuted
                                            font.pixelSize: 13
                                            elide: Text.ElideRight
                                        }
                                        Row {
                                            spacing: 5
                                            ColorDot { anchors.verticalCenter: parent.verticalCenter; hex: crow.modelData.colorHex; visible: hex.length > 0 }
                                            Text {
                                                text: crow.modelData.exists ? root.colorName(crow.modelData.colorKey) : App.strings.fc_missing
                                                color: Theme.textMuted
                                                font.pixelSize: 11
                                            }
                                        }
                                    }
                                    ChipButton {
                                        text: App.strings.fc_restore
                                        fontSize: 11
                                        implicitHeight: 26
                                        onClicked: Folders.restoreFolder(crow.modelData.path)
                                    }
                                }
                            }
                        }
                    }

                    // ---------- Explorer Right-click মেনু ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: menuCol.implicitHeight + padding * 2
                        visible: Folders.contextMenuSupported
                        padding: 14

                        ColumnLayout {
                            id: menuCol
                            width: parent.width
                            spacing: 8
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                IconBadge { icon: "list"; size: 34; colorA: "#38BDF8"; colorB: "#2563EB" }
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.fc_menu_card
                                    color: Theme.text
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    wrapMode: Text.WordWrap
                                }
                                GlassSwitch {
                                    checked: Folders.contextMenuEnabled
                                    onToggled: (v) => Folders.setContextMenuEnabled(v)
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.fc_menu_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                        }
                    }

                    // ---------- ইতিহাস ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: histCol.implicitHeight + padding * 2
                        padding: 14
                        glow: false

                        ColumnLayout {
                            id: histCol
                            width: parent.width
                            spacing: 6
                            SectionHeader { icon: "clock"; text: App.strings.fc_history }
                            Text {
                                visible: Folders.history.length === 0
                                text: App.strings.fc_history_empty
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }
                            Repeater {
                                model: Folders.history.slice(0, 8)
                                delegate: RowLayout {
                                    id: hrow
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 8
                                    ColorDot {
                                        hex: hrow.modelData.action === "apply" ? hrow.modelData.colorHex : ""
                                        border.color: Theme.textMuted
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Text {
                                            Layout.fillWidth: true
                                            text: hrow.modelData.name
                                            color: Theme.text
                                            font.pixelSize: 12
                                            elide: Text.ElideRight
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: (hrow.modelData.action === "apply"
                                                   ? App.strings.fc_hist_apply + ": " + root.colorName(hrow.modelData.colorKey)
                                                   : App.strings.fc_hist_restore)
                                                  + "  ·  " + root.formatTime(hrow.modelData.at)
                                            color: Theme.textMuted
                                            font.pixelSize: 11
                                            elide: Text.ElideRight
                                        }
                                    }
                                }
                            }
                        }
                    }

                    // ---------- কীভাবে কাজ করে ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: howCol.implicitHeight + padding * 2
                        padding: 14
                        glow: false
                        ColumnLayout {
                            id: howCol
                            width: parent.width
                            spacing: 6
                            SectionHeader { icon: "shield"; text: App.strings.fc_how_title }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.fc_how_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                                lineHeight: 1.15
                            }
                        }
                    }
                }
            }
        }
    }

    // ================= ডায়ালগ =================
    FolderDialog {
        id: folderDialog
        objectName: "folderDialog"
        title: App.strings.fc_dialog_folder
        onAccepted: Folders.addFolders([selectedFolder])
    }

    FileDialog {
        id: imageDialog
        title: App.strings.fc_dialog_image
        fileMode: FileDialog.OpenFile
        nameFilters: [App.strings.file_filter_images + " (*.png *.jpg *.jpeg *.bmp *.webp *.ico)"]
        onAccepted: Folders.applyImage(selectedFile)
    }

    ColorDialog {
        id: colorDialog
        title: App.strings.fc_dialog_color
        onAccepted: root.choose("custom", selectedColor.toString())
    }

    ConfirmDialog {
        id: confirmRestoreAll
        objectName: "confirmRestoreAll"
        icon: "refresh"
        title: App.strings.fc_confirm_restore_all_title
        message: App.strings.fc_confirm_restore_all.arg(Folders.customized.length)
        confirmText: App.strings.fc_restore_all
        onConfirmed: Folders.restoreAll()
    }
}
