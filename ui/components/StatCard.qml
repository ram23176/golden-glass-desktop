// সিস্টেম তথ্যের কার্ড (CPU, RAM, Disk, Battery, Network)।
// percent < 0 হলে প্রোগ্রেস বার লুকানো থাকে।
import QtQuick
import QtQuick.Layouts
import "../themes"

GlassCard {
    id: root
    property string icon: ""
    property color colorA: Theme.gold
    property color colorB: Theme.orange
    property string title: ""
    property string value: ""
    property string detail: ""
    property real percent: -1
    property color barColor: Theme.usageColor(percent)

    hoverable: true
    glowColor: colorA
    glowIdle: 0.22
    padding: 16
    implicitHeight: 132

    ColumnLayout {
        anchors.fill: parent
        spacing: 6

        RowLayout {
            spacing: 10
            Layout.fillWidth: true
            IconBadge { icon: root.icon; colorA: root.colorA; colorB: root.colorB; size: 34 }
            Text {
                text: root.title
                color: Theme.textMuted
                font.pixelSize: 13
                font.weight: Font.DemiBold
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        Text {
            text: root.value
            color: Theme.text
            font.pixelSize: 22
            font.weight: Font.Bold
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Text {
            text: root.detail
            color: Theme.textMuted
            font.pixelSize: 12
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        Item { Layout.fillHeight: true }

        GlassProgressBar {
            Layout.fillWidth: true
            visible: root.percent >= 0
            value: root.percent
            barColor: root.barColor
        }
    }
}
