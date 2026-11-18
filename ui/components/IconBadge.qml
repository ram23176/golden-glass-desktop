// রঙিন গ্রেডিয়েন্ট বাক্সের ভেতরে সাদা আইকন (Quick Access, System Info কার্ডে)।
import QtQuick
import "../themes"

Rectangle {
    id: root
    property string icon: ""
    property color colorA: Theme.gold
    property color colorB: Theme.orange
    property int size: 44
    property color iconColor: "#FFFFFF"

    width: size
    height: size
    radius: size * 0.3
    border.width: 1
    border.color: Qt.rgba(1, 1, 1, 0.28)
    gradient: Gradient {
        GradientStop { position: 0.0; color: root.colorA }
        GradientStop { position: 1.0; color: root.colorB }
    }

    // ছোট ঝলক
    Rectangle {
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: 2 }
        height: parent.height * 0.45
        radius: root.radius - 2
        gradient: Gradient {
            GradientStop { position: 0.0; color: Qt.rgba(1, 1, 1, 0.35) }
            GradientStop { position: 1.0; color: "transparent" }
        }
    }

    SvgIcon {
        anchors.centerIn: parent
        name: root.icon
        size: Math.round(root.size * 0.52)
        color: root.iconColor
    }
}
