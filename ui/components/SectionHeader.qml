// সেকশনের শিরোনাম (আইকন + লেখা)।
import QtQuick
import "../themes"

Row {
    id: root
    property string icon: ""
    property string text: ""
    spacing: 10

    SvgIcon {
        anchors.verticalCenter: parent.verticalCenter
        name: root.icon
        size: 20
        color: Theme.accentText
    }
    Text {
        anchors.verticalCenter: parent.verticalCenter
        text: root.text
        color: Theme.text
        font.pixelSize: 17
        font.weight: Font.Bold
    }
}
