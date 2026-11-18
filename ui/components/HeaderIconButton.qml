// Header-এর গোল কাচের বাটন (নোটিফিকেশন, ডার্ক মোড, ভাষা)।
import QtQuick
import QtQuick.Controls
import "../themes"

Item {
    id: root
    property string icon: ""
    property string label: ""       // আইকনের বদলে লেখা (যেমন "EN")
    property string tip: ""
    property bool showDot: false
    property int size: 42
    property bool highlighted: false   // সোনালি (যেমন Play বাটন)
    signal clicked()

    width: size
    height: size
    scale: !Theme.animations ? 1.0 : (tap.pressed ? 0.92 : (hover.hovered ? 1.07 : 1.0))
    Behavior on scale { NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutBack } }

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: root.highlighted ? (hover.hovered ? Qt.lighter(Theme.accent, 1.12) : Theme.accent)
                                : (hover.hovered ? Theme.glassHover : Theme.glassInput)
        border.width: 1
        border.color: hover.hovered ? Theme.borderHover : Theme.border
    }

    SvgIcon {
        anchors.centerIn: parent
        visible: root.label.length === 0
        name: root.icon
        size: Math.round(root.size * 0.47)
        color: root.highlighted ? Theme.textOnGold : Theme.accentText
    }
    Text {
        anchors.centerIn: parent
        visible: root.label.length > 0
        text: root.label
        color: Theme.accentText
        font.pixelSize: 13
        font.weight: Font.Bold
    }

    Rectangle {
        visible: root.showDot
        width: 9; height: 9; radius: 4.5
        color: Theme.red
        anchors { top: parent.top; right: parent.right; topMargin: 7; rightMargin: 8 }
    }

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { id: tap; onTapped: root.clicked() }

    ToolTip.visible: hover.hovered && root.tip.length > 0
    ToolTip.text: root.tip
    ToolTip.delay: 600
}
