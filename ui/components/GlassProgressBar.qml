// রঙিন প্রোগ্রেস/স্টোরেজ বার।  value: 0–100
import QtQuick
import "../themes"

Item {
    id: root
    property real value: 0
    property color barColor: Theme.gold

    implicitHeight: 8
    implicitWidth: 120

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Theme.track
    }

    Rectangle {
        height: parent.height
        width: Math.max(height, parent.width * Math.min(Math.max(root.value, 0), 100) / 100)
        radius: height / 2
        visible: root.value > 0
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Qt.darker(root.barColor, 1.25) }
            GradientStop { position: 1.0; color: Qt.lighter(root.barColor, 1.15) }
        }
        Behavior on width { NumberAnimation { duration: Theme.animSlow; easing.type: Easing.OutCubic } }

        // উপরের ঝলক
        Rectangle {
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 1 }
            height: parent.height / 2 - 1
            radius: height / 2
            color: Qt.rgba(1, 1, 1, 0.30)
        }
    }
}
