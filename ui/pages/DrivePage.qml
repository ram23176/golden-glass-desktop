// 💾 Drive Storage Monitor
// (১) অ্যাপের নিজস্ব মনিটর: প্রতিটি ড্রাইভের কার্ড, স্বয়ংক্রিয়/নিজস্ব রং
// (২) আলাদা ফিচার: File Explorer-এর আসল ড্রাইভ আইকন
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    property string popupLetter: ""
    readonly property var popupDrive: {
        var list = Drives.drives
        for (var i = 0; i < list.length; i++)
            if (list[i].letter === popupLetter) return list[i]
        return ({})
    }
    // ColorDialog কার জন্য খোলা হয়েছে: "bar" / "band:<নাম>" / "icon"
    property string colorTarget: ""

    function openColorDialog(target, current) {
        colorTarget = target
        colorDialog.selectedColor = current
        colorDialog.open()
    }

    onVisibleChanged: Drives.setActive(visible)
    Component.onCompleted: Drives.setActive(visible)

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // ================= শিরোনাম ও সারসংক্ষেপ =================
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { text: App.strings.nav_drive_monitor; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.dr_subtitle
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
            ChipButton { icon: "drive"; text: App.strings.dr_count.arg(Drives.summary.count) }
            ChipButton { icon: "disk"; text: App.strings.dr_total_all.arg(Drives.summary.totalText) }
            ChipButton { icon: "check"; text: App.strings.dr_free_all.arg(Drives.summary.freeText) }

            // লাইভ সূচক
            Rectangle {
                width: liveRow.implicitWidth + 20
                height: 34
                radius: 17
                color: Qt.rgba(0.13, 0.77, 0.37, 0.15)
                border.width: 1
                border.color: Qt.rgba(0.13, 0.77, 0.37, 0.6)
                Row {
                    id: liveRow
                    anchors.centerIn: parent
                    spacing: 6
                    Rectangle {
                        id: liveDot
                        anchors.verticalCenter: parent.verticalCenter
                        width: 9; height: 9; radius: 4.5
                        color: Theme.green
                        SequentialAnimation on opacity {
                            running: Theme.animations && root.visible
                            loops: Animation.Infinite
                            NumberAnimation { to: 0.25; duration: 700 }
                            NumberAnimation { to: 1.0; duration: 700 }
                        }
                    }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: App.strings.dr_live
                        color: Theme.green
                        font.pixelSize: 12
                        font.weight: Font.Bold
                    }
                }
            }
            HeaderIconButton { icon: "refresh"; tip: App.strings.dr_refresh; onClicked: Drives.refresh() }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= ড্রাইভ কার্ড =================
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
                    columns: width >= 700 ? 2 : 1
                    columnSpacing: 14
                    rowSpacing: 14

                    Repeater {
                        model: Drives.drives
                        delegate: DriveCard {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.alignment: Qt.AlignTop
                            drive: modelData
                            onOpenClicked: Drives.openDrive(modelData.letter)
                            onBarColorClicked: {
                                root.popupLetter = modelData.letter
                                barPopup.open()
                            }
                            onExplorerIconClicked: {
                                root.popupLetter = modelData.letter
                                iconPopup.prepare()
                                iconPopup.open()
                            }
                        }
                    }
                }
            }

            // ================= ডান প্যানেল =================
            Flickable {
                Layout.preferredWidth: 320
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

                    // ---- রঙের নিয়ম (Automatic Storage Color) ----
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: legendCol.implicitHeight + padding * 2
                        padding: 16
                        ColumnLayout {
                            id: legendCol
                            width: parent.width
                            spacing: 10
                            RowLayout {
                                Layout.fillWidth: true
                                SectionHeader { icon: "palette"; text: App.strings.dr_legend_title }
                                Item { Layout.fillWidth: true }
                                ChipButton {
                                    text: App.strings.dr_reset_colors
                                    fontSize: 11
                                    implicitHeight: 28
                                    onClicked: Drives.resetBandColors()
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.dr_legend_hint
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                            Repeater {
                                model: ["good", "warn", "low", "critical"]
                                delegate: Rectangle {
                                    id: bandRow
                                    required property string modelData
                                    Layout.fillWidth: true
                                    implicitHeight: 46
                                    radius: 12
                                    color: bandHover.hovered ? Theme.glassHover : Theme.glassInput
                                    border.width: 1
                                    border.color: Theme.border
                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 10
                                        anchors.rightMargin: 12
                                        spacing: 12
                                        Rectangle {
                                            width: 28; height: 28; radius: 8
                                            color: Drives.bandColors[bandRow.modelData] || "#888888"
                                            border.width: 2
                                            border.color: Qt.rgba(1, 1, 1, 0.6)
                                        }
                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 0
                                            Text {
                                                text: App.strings["band_" + bandRow.modelData]
                                                color: Theme.text
                                                font.pixelSize: 13
                                                font.weight: Font.Bold
                                            }
                                            Text {
                                                text: App.strings["band_range_" + bandRow.modelData]
                                                color: Theme.textMuted
                                                font.pixelSize: 11
                                            }
                                        }
                                        SvgIcon { name: "palette"; size: 16; color: Theme.textMuted }
                                    }
                                    HoverHandler { id: bandHover; cursorShape: Qt.PointingHandCursor }
                                    TapHandler {
                                        onTapped: root.openColorDialog("band:" + bandRow.modelData,
                                                                       Drives.bandColors[bandRow.modelData])
                                    }
                                }
                            }
                        }
                    }

                    // ---- File Explorer ড্রাইভ আইকন (আলাদা ফিচার) ----
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: expCol.implicitHeight + padding * 2
                        padding: 16
                        glowColor: Theme.blue
                        ColumnLayout {
                            id: expCol
                            width: parent.width
                            spacing: 10
                            RowLayout {
                                spacing: 10
                                IconBadge { icon: "monitor"; size: 34; colorA: "#38BDF8"; colorB: "#2563EB" }
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.dr_explorer_card
                                    color: Theme.text
                                    font.pixelSize: 14
                                    font.weight: Font.Bold
                                    wrapMode: Text.WordWrap
                                }
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.dr_explorer_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                            Text {
                                text: Drives.explorerIconCount > 0
                                      ? App.strings.dr_explorer_count.arg(Drives.explorerIconCount)
                                      : App.strings.dr_explorer_none
                                color: Drives.explorerIconCount > 0 ? Theme.accentText : Theme.textMuted
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            GlowButton {
                                Layout.fillWidth: true
                                visible: Drives.explorerIconCount > 0
                                primary: false
                                fontSize: 13
                                icon: "refresh"
                                text: App.strings.dr_restore_all
                                onClicked: Drives.restoreAllExplorerIcons()
                            }
                        }
                    }
                }
            }
        }
    }

    // ================= অ্যাপের বারের রং (শুধু অ্যাপের ভেতরে) =================
    Popup {
        id: barPopup
        objectName: "barPopup"
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 470
        padding: 0
        modal: true
        focus: true
        Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
        background: Item {}

        contentItem: GlassCard {
            implicitHeight: barCol.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 22
            fillColor: Theme.popupFill
            ColumnLayout {
                id: barCol
                width: parent.width
                spacing: 14
                Text {
                    Layout.fillWidth: true
                    text: App.strings.dr_bar_popup_title.arg(root.popupLetter + ":")
                    color: Theme.text
                    font.pixelSize: 17
                    font.weight: Font.Bold
                    wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.dr_bar_popup_note
                    color: Theme.textMuted
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }
                ChipButton {
                    icon: "sparkle"
                    text: App.strings.dr_auto
                    active: (root.popupDrive.customColor || "") === ""
                    onClicked: {
                        Drives.setMonitorColor(root.popupLetter, "")
                        barPopup.close()
                    }
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 10
                    Repeater {
                        model: Folders.palette
                        delegate: Rectangle {
                            id: sw
                            required property var modelData
                            readonly property bool active: (root.popupDrive.customColor || "").toUpperCase() === modelData.hex.toUpperCase()
                            width: 34; height: 34; radius: 17
                            color: modelData.hex
                            border.width: active ? 3 : 1
                            border.color: active ? Theme.gold : Qt.rgba(1, 1, 1, 0.45)
                            HoverHandler { cursorShape: Qt.PointingHandCursor }
                            TapHandler {
                                onTapped: {
                                    Drives.setMonitorColor(root.popupLetter, sw.modelData.hex)
                                    barPopup.close()
                                }
                            }
                        }
                    }
                    ChipButton {
                        icon: "plus"
                        text: App.strings.dr_custom
                        onClicked: {
                            barPopup.close()
                            root.openColorDialog("bar", root.popupDrive.barColor || "#FFB800")
                        }
                    }
                }
                RowLayout {
                    Item { Layout.fillWidth: true }
                    GlowButton { text: App.strings.btn_close; primary: false; onClicked: barPopup.close() }
                }
            }
        }
    }

    // ================= File Explorer-এর আসল ড্রাইভ আইকন =================
    Popup {
        id: iconPopup
        objectName: "iconPopup"
        property string mode: "original"     // original | auto | color
        property string hex: "#FFB800"

        function prepare() {
            var m = root.popupDrive.explorerMode || ""
            mode = m === "" ? "auto" : m
            hex = root.popupDrive.explorerColor || "#FFB800"
        }
        readonly property string previewHex: mode === "auto" ? (root.popupDrive.autoColor || "#FFB800") : hex

        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 520
        padding: 0
        modal: true
        focus: true
        Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
        background: Item {}

        contentItem: GlassCard {
            implicitHeight: iconCol.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 22
            glowColor: Theme.blue
            fillColor: Theme.popupFill
            ColumnLayout {
                id: iconCol
                width: parent.width
                spacing: 14
                Text {
                    Layout.fillWidth: true
                    text: App.strings.dr_icon_popup_title.arg(root.popupLetter + ":")
                    color: Theme.text
                    font.pixelSize: 17
                    font.weight: Font.Bold
                    wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.dr_icon_popup_note
                    color: Theme.textMuted
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                }

                // এখন → পরে
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 18
                    ColumnLayout {
                        spacing: 4
                        Text { Layout.alignment: Qt.AlignHCenter; text: App.strings.dr_now; color: Theme.textMuted; font.pixelSize: 12 }
                        Image {
                            Layout.preferredWidth: 72
                            Layout.preferredHeight: 72
                            source: iconPopup.visible ? (root.popupDrive.shellIconUrl || "") : ""
                            sourceSize: Qt.size(96, 96)
                            asynchronous: true
                            cache: false
                        }
                    }
                    SvgIcon { name: "chevron-right"; size: 28; color: Theme.accentText }
                    ColumnLayout {
                        spacing: 4
                        Text { Layout.alignment: Qt.AlignHCenter; text: App.strings.dr_after; color: Theme.accentText; font.pixelSize: 12; font.weight: Font.Bold }
                        Item {
                            Layout.preferredWidth: 72
                            Layout.preferredHeight: 72
                            Image {
                                anchors.fill: parent
                                visible: iconPopup.mode !== "original"
                                source: "image://driveicon/" + iconPopup.previewHex.replace("#", "") + "/" + (root.popupDrive.kind || "ssd")
                                sourceSize: Qt.size(144, 144)
                            }
                            Text {
                                anchors.centerIn: parent
                                width: parent.width
                                visible: iconPopup.mode === "original"
                                text: "Windows"
                                horizontalAlignment: Text.AlignHCenter
                                color: Theme.textMuted
                                font.pixelSize: 13
                                font.weight: Font.Bold
                            }
                        }
                    }
                }

                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    ChipButton {
                        icon: "refresh"
                        text: App.strings.dr_icon_original
                        active: iconPopup.mode === "original"
                        onClicked: iconPopup.mode = "original"
                    }
                    ChipButton {
                        icon: "sparkle"
                        text: App.strings.dr_icon_auto
                        active: iconPopup.mode === "auto"
                        onClicked: iconPopup.mode = "auto"
                    }
                    ChipButton {
                        icon: "palette"
                        text: App.strings.dr_icon_color
                        active: iconPopup.mode === "color"
                        onClicked: iconPopup.mode = "color"
                    }
                }

                Flow {
                    Layout.fillWidth: true
                    visible: iconPopup.mode === "color"
                    spacing: 10
                    Repeater {
                        model: Folders.palette
                        delegate: Rectangle {
                            id: isw
                            required property var modelData
                            readonly property bool active: iconPopup.hex.toUpperCase() === modelData.hex.toUpperCase()
                            width: 32; height: 32; radius: 16
                            color: modelData.hex
                            border.width: active ? 3 : 1
                            border.color: active ? Theme.gold : Qt.rgba(1, 1, 1, 0.45)
                            HoverHandler { cursorShape: Qt.PointingHandCursor }
                            TapHandler { onTapped: iconPopup.hex = isw.modelData.hex }
                        }
                    }
                    ChipButton {
                        icon: "plus"
                        text: App.strings.dr_custom
                        onClicked: root.openColorDialog("icon", iconPopup.hex)
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Item { Layout.fillWidth: true }
                    GlowButton { text: App.strings.btn_cancel; primary: false; onClicked: iconPopup.close() }
                    GlowButton {
                        text: App.strings.dr_icon_apply
                        icon: "check"
                        onClicked: {
                            if (iconPopup.mode === "original") {
                                if ((root.popupDrive.explorerMode || "") !== "")
                                    Drives.restoreExplorerIcon(root.popupLetter)
                            } else {
                                Drives.applyExplorerIcon(root.popupLetter, iconPopup.mode, iconPopup.hex)
                            }
                            iconPopup.close()
                        }
                    }
                }
            }
        }
    }

    ColorDialog {
        id: colorDialog
        onAccepted: {
            var hex = selectedColor.toString()
            if (root.colorTarget === "bar")
                Drives.setMonitorColor(root.popupLetter, hex)
            else if (root.colorTarget === "icon")
                iconPopup.hex = hex.toUpperCase()
            else if (root.colorTarget.indexOf("band:") === 0)
                Drives.setBandColor(root.colorTarget.substring(5), hex)
        }
    }
}
