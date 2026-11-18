// Dashboard-এর দ্রুত অ্যাক্সেস কার্ড — ক্লিক করলে সংশ্লিষ্ট পেজে যায়।
import QtQuick
import QtQuick.Layouts
import "../themes"

GlassCard {
    id: root
    property string icon: ""
    property string title: ""
    property string subtitle: ""
    property color colorA: Theme.gold
    property color colorB: Theme.orange

    hoverable: true
    glowColor: colorA
    padding: 16
    implicitHeight: 88

    RowLayout {
        anchors.fill: parent
        spacing: 14

        IconBadge {
            icon: root.icon
            colorA: root.colorA
            colorB: root.colorB
            size: 50
            rotation: (root.hovered && Theme.animations) ? -6 : 0
            Behavior on rotation { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            Text {
                text: root.title
                color: Theme.text
                font.pixelSize: 15
                font.weight: Font.Bold
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Text {
                text: root.subtitle
                color: Theme.textMuted
                font.pixelSize: 12
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }
    }
}
