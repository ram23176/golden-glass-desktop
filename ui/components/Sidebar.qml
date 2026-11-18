// বাম পাশের Navigation Sidebar: লোগো, মেনু, নিচে ভার্সন কার্ড।
import QtQuick
import QtQuick.Layouts
import "../themes"

GlassCard {
    id: root
    property var items: []          // [{ key, icon }]
    property int currentIndex: 0
    signal navigate(int index)
    signal dragRequested()          // লোগো ধরে উইন্ডো সরানো

    radius: Theme.radiusLarge
    padding: 14
    glowIdle: 0.22

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        // ---- লোগো ও নাম ----
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 62

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 4
                spacing: 12
                Image {
                    source: "../../assets/images/logo.svg"
                    sourceSize: Qt.size(96, 96)
                    Layout.preferredWidth: 48
                    Layout.preferredHeight: 48
                    smooth: true
                }
                ColumnLayout {
                    spacing: 0
                    Layout.fillWidth: true
                    Text {
                        text: "Golden Glass"
                        color: Theme.text
                        font.pixelSize: 18
                        font.weight: Font.Bold
                    }
                    Text {
                        text: "Desktop"
                        color: Theme.accentText
                        font.pixelSize: 15
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: "v" + App.appVersion + " · " + App.strings.edition_free
                        color: Theme.textMuted
                        font.pixelSize: 11
                    }
                }
            }
            DragHandler {
                target: null
                onActiveChanged: if (active) root.dragRequested()
            }
        }

        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

        // ---- মেনু (ছোট স্ক্রিনে স্ক্রল করা যায়) ----
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 4
            boundsBehavior: Flickable.StopAtBounds
            model: root.items
            delegate: SidebarItem {
                required property var modelData
                required property int index
                width: list.width
                icon: modelData.icon
                label: App.strings[modelData.key]
                active: index === root.currentIndex
                onClicked: root.navigate(index)
            }
        }

        // ---- ভার্সন কার্ড ----
        GlassCard {
            Layout.fillWidth: true
            Layout.preferredHeight: 96
            padding: 12
            glow: false
            fillColor: Theme.glassStrong

            RowLayout {
                anchors.fill: parent
                spacing: 12
                IconBadge {
                    icon: "check"
                    size: 40
                    colorA: Theme.green
                    colorB: "#15803D"
                }
                ColumnLayout {
                    spacing: 1
                    Layout.fillWidth: true
                    Text {
                        text: "v" + App.appVersion
                        color: Theme.text
                        font.pixelSize: 15
                        font.weight: Font.Bold
                    }
                    Text {
                        text: App.strings.version_card_title
                        color: Theme.accentText
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                    Text {
                        text: App.strings.version_card_desc
                        color: Theme.textMuted
                        font.pixelSize: 11
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }
                }
            }
        }
    }
}
