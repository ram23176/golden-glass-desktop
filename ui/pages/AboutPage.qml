// ℹ️ সফটওয়্যার সম্পর্কে — ভার্সন, প্রকাশক, গোপনীয়তা ও ডেটা ফোল্ডার।
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Flickable {
    id: root
    contentWidth: width
    contentHeight: column.implicitHeight + 8
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    component InfoRow: RowLayout {
        property string label: ""
        property string value: ""
        Layout.fillWidth: true
        spacing: 12
        Text { text: parent.label; color: Theme.textMuted; font.pixelSize: 14; Layout.preferredWidth: 140 }
        Text { text: parent.value; color: Theme.text; font.pixelSize: 14; font.weight: Font.DemiBold; Layout.fillWidth: true }
    }

    component NoteRow: RowLayout {
        property string icon: ""
        property string text: ""
        property color colorA: Theme.gold
        property color colorB: Theme.orange
        Layout.fillWidth: true
        spacing: 14
        IconBadge { icon: parent.icon; size: 38; colorA: parent.colorA; colorB: parent.colorB }
        Text {
            text: parent.text
            color: Theme.text
            font.pixelSize: 14
            wrapMode: Text.WordWrap
            Layout.fillWidth: true
        }
    }

    ColumnLayout {
        id: column
        width: Math.min(root.width - 4, 760)
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 16

        GlassCard {
            Layout.fillWidth: true
            Layout.preferredHeight: inner.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 30
            glowIdle: 0.45

            ColumnLayout {
                id: inner
                width: parent.width
                spacing: 16

                RowLayout {
                    spacing: 20
                    Image {
                        source: "../../assets/images/logo.svg"
                        sourceSize: Qt.size(192, 192)
                        Layout.preferredWidth: 92
                        Layout.preferredHeight: 92
                    }
                    ColumnLayout {
                        spacing: 2
                        Text { text: App.appName; color: Theme.text; font.pixelSize: 30; font.weight: Font.Black }
                        Text { text: App.strings.app_subtitle; color: Theme.accentText; font.pixelSize: 15 }
                    }
                }

                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

                InfoRow { label: App.strings.about_version; value: App.appVersion }
                InfoRow { label: App.strings.about_edition; value: App.appEdition }
                InfoRow { label: App.strings.about_publisher; value: App.publisher }

                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

                NoteRow { icon: "gift"; text: App.strings.about_free_note; colorA: "#22C55E"; colorB: "#15803D" }
                NoteRow { icon: "shield"; text: App.strings.about_privacy; colorA: "#38BDF8"; colorB: "#2563EB" }
            }
        }

        GlassCard {
            Layout.fillWidth: true
            Layout.preferredHeight: folderRow.implicitHeight + padding * 2
            padding: 20
            RowLayout {
                id: folderRow
                width: parent.width
                spacing: 14
                IconBadge { icon: "folder"; size: 42; colorA: Theme.accent; colorB: Theme.accent2 }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Text { text: App.strings.about_data_folder; color: Theme.text; font.pixelSize: 15; font.weight: Font.Bold }
                    TextEdit {
                        text: App.dataDir
                        readOnly: true
                        selectByMouse: true
                        color: Theme.textMuted
                        selectionColor: Theme.orange
                        font.pixelSize: 12
                        wrapMode: TextEdit.WrapAnywhere
                        Layout.fillWidth: true
                    }
                }
                GlowButton {
                    text: App.strings.about_open_folder
                    icon: "folder"
                    primary: false
                    onClicked: App.openDataFolder()
                }
            }
        }
    }
}
