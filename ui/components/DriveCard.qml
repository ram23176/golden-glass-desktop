// একটি ড্রাইভের 3D Golden Glass কার্ড: আইকন, নাম, ধরন, রঙিন স্টোরেজ বার, ব্যবহৃত/ফাঁকা/মোট।
//   DriveCard { drive: modelData; onBarColorClicked: ...; onExplorerIconClicked: ... }
import QtQuick
import QtQuick.Layouts
import "../themes"

GlassCard {
    id: root
    property var drive: ({})
    signal openClicked()
    signal barColorClicked()
    signal explorerIconClicked()

    readonly property bool ready: drive.ready === true
    readonly property bool lowSpace: ready && (drive.band === "low" || drive.band === "critical")
    readonly property color barColor: drive.barColor || Theme.gold

    glowColor: barColor
    glowIdle: lowSpace ? 0.75 : 0.35
    padding: 18
    implicitHeight: col.implicitHeight + padding * 2

    component Tag: Rectangle {
        property string text: ""
        property color tint: Theme.accentText
        width: tagText.implicitWidth + 16
        height: 22
        radius: 11
        color: Qt.rgba(tint.r, tint.g, tint.b, 0.16)
        border.width: 1
        border.color: Qt.rgba(tint.r, tint.g, tint.b, 0.5)
        Text {
            id: tagText
            anchors.centerIn: parent
            text: parent.text
            color: parent.tint
            font.pixelSize: 11
            font.weight: Font.DemiBold
        }
    }

    component Stat: ColumnLayout {
        id: stat
        property string label: ""
        property string value: ""
        property color dot: Theme.textMuted
        Layout.fillWidth: true
        spacing: 1
        // ভেতরের অংশগুলোও fillWidth না হলে বাইরের layout এই কলামকে চওড়া করতে পারে না
        Row {
            Layout.fillWidth: true
            spacing: 6
            Rectangle { width: 8; height: 8; radius: 4; color: stat.dot; anchors.verticalCenter: parent.verticalCenter }
            Text { text: stat.label; color: Theme.textMuted; font.pixelSize: 11 }
        }
        Text { Layout.fillWidth: true; text: stat.value; color: Theme.text; font.pixelSize: 14; font.weight: Font.Bold }
    }

    ColumnLayout {
        id: col
        width: parent.width
        spacing: 12

        // ---- উপরের সারি: আইকন, নাম, ধরন, ব্যবহারের % ----
        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            Image {
                Layout.preferredWidth: 64
                Layout.preferredHeight: 64
                source: root.drive.iconUrl || ""
                sourceSize: Qt.size(128, 128)
                smooth: true
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Text {
                    Layout.fillWidth: true
                    text: (root.drive.label || App.strings.dr_default_name) + " (" + root.drive.letter + ":)"
                    color: Theme.text
                    font.pixelSize: 17
                    font.weight: Font.Bold
                    elide: Text.ElideRight
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Tag { text: App.strings["dr_kind_" + root.drive.kind] || root.drive.kind; tint: Theme.blue }
                    Tag { visible: (root.drive.fs || "").length > 0; text: root.drive.fs || ""; tint: Theme.purple }
                    Tag { visible: root.drive.isSystem === true; text: App.strings.dr_system; tint: Theme.accentText }
                }
                Text {
                    Layout.fillWidth: true
                    visible: (root.drive.model || "").length > 0
                    text: root.drive.model || ""
                    color: Theme.textMuted
                    font.pixelSize: 11
                    elide: Text.ElideRight
                }
            }

            ColumnLayout {
                visible: root.ready
                spacing: 0
                Text {
                    Layout.alignment: Qt.AlignRight
                    text: Math.round(root.drive.usedPercent || 0) + "%"
                    color: root.barColor
                    font.pixelSize: 28
                    font.weight: Font.Black
                }
                Text {
                    Layout.alignment: Qt.AlignRight
                    text: App.strings.dr_used
                    color: Theme.textMuted
                    font.pixelSize: 11
                }
            }
        }

        // ---- রঙিন স্টোরেজ বার ----
        GlassProgressBar {
            Layout.fillWidth: true
            visible: root.ready
            implicitHeight: 16
            value: root.drive.usedPercent || 0
            barColor: root.barColor
        }

        RowLayout {
            Layout.fillWidth: true
            visible: root.ready
            Text {
                Layout.fillWidth: true
                text: App.strings.dr_free_of.arg(root.drive.freeText || "").arg(root.drive.totalText || "")
                color: Theme.text
                font.pixelSize: 13
            }
            Rectangle {
                visible: root.lowSpace
                width: warnRow.implicitWidth + 16
                height: 24
                radius: 12
                color: Theme.red
                Row {
                    id: warnRow
                    anchors.centerIn: parent
                    spacing: 5
                    SvgIcon { anchors.verticalCenter: parent.verticalCenter; name: "info"; size: 13; color: "#FFFFFF" }
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: App.strings.dr_low_warning
                        color: "#FFFFFF"
                        font.pixelSize: 11
                        font.weight: Font.Bold
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: root.ready
            spacing: 10
            Stat { Layout.fillWidth: true; Layout.preferredWidth: 1; label: App.strings.dr_used; value: root.drive.usedText || ""; dot: root.barColor }
            Stat { Layout.fillWidth: true; Layout.preferredWidth: 1; label: App.strings.dr_free; value: root.drive.freeText || ""; dot: Theme.textMuted }
            Stat { Layout.fillWidth: true; Layout.preferredWidth: 1; label: App.strings.dr_total; value: root.drive.totalText || ""; dot: Theme.text }
        }

        Text {
            visible: !root.ready
            text: App.strings.dr_no_media
            color: Theme.textMuted
            font.pixelSize: 13
        }

        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

        // ---- বাটন ----
        Flow {
            Layout.fillWidth: true
            spacing: 8
            ChipButton {
                icon: "folder"
                text: App.strings.dr_open
                fontSize: 12
                implicitHeight: 30
                onClicked: root.openClicked()
            }
            ChipButton {
                icon: "palette"
                text: App.strings.dr_bar_color + ((root.drive.customColor || "").length > 0 ? "" : " · " + App.strings.dr_auto)
                fontSize: 12
                implicitHeight: 30
                onClicked: root.barColorClicked()
            }
            ChipButton {
                icon: "monitor"
                active: (root.drive.explorerMode || "").length > 0
                text: App.strings.dr_explorer_icon
                fontSize: 12
                implicitHeight: 30
                onClicked: root.explorerIconClicked()
            }
        }
    }
}
