// উইন্ডোর Minimize / Maximize / Close বাটন।
import QtQuick
import QtQuick.Controls
import "../themes"

Item {
    id: root
    property string icon: ""
    property string tip: ""
    property bool danger: false
    signal clicked()

    width: 40
    height: 36

    Rectangle {
        anchors.fill: parent
        radius: 10
        color: root.danger ? "#E81123" : Theme.glassHover
        opacity: hover.hovered ? 1.0 : 0.0
        Behavior on opacity { NumberAnimation { duration: Theme.animFast } }
    }

    SvgIcon {
        anchors.centerIn: parent
        name: root.icon
        size: 16
        color: (hover.hovered && root.danger) ? "#FFFFFF" : Theme.text
    }

    HoverHandler { id: hover }
    TapHandler { onTapped: root.clicked() }

    ToolTip.visible: hover.hovered && root.tip.length > 0
    ToolTip.text: root.tip
    ToolTip.delay: 600
}
