// গোল "চিপ" বাটন — ক্যাটাগরি ফিল্টার, সময় নির্বাচন, Sequential/Random ইত্যাদিতে।
import QtQuick
import "../themes"

Rectangle {
    id: root
    property string text: ""
    property string icon: ""
    property bool active: false
    property bool dimmed: false
    property int fontSize: 13
    signal clicked()

    implicitWidth: row.implicitWidth + 26
    implicitHeight: 34
    radius: height / 2
    opacity: dimmed && !active ? 0.55 : 1.0
    color: active ? Theme.gold : (hover.hovered ? Theme.glassHover : Theme.glassInput)
    border.width: 1
    border.color: active ? Theme.accentEdge : (hover.hovered ? Theme.borderHover : Theme.border)
    Behavior on color { ColorAnimation { duration: Theme.animFast } }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 6
        SvgIcon {
            anchors.verticalCenter: parent.verticalCenter
            visible: root.icon.length > 0
            name: root.icon
            size: 15
            color: root.active ? Theme.textOnGold : Theme.accentText
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: root.text
            color: root.active ? Theme.textOnGold : Theme.text
            font.pixelSize: root.fontSize
            font.weight: root.active ? Font.Bold : Font.Normal
        }
    }

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: root.clicked() }
}
