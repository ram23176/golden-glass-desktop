// Sidebar-এর একটি মেনু আইটেম। active হলে সোনালি গ্রেডিয়েন্ট ও গ্লো।
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root
    property string icon: ""
    property string label: ""
    property bool active: false
    signal clicked()

    implicitHeight: 44

    // সক্রিয় আইটেমের গ্লো
    Rectangle {
        anchors.fill: parent
        anchors.margins: 4
        radius: 12
        color: Theme.glowColor
        visible: Theme.glowLevel > 0
        opacity: root.active ? 0.55 * Math.min(1.0, Theme.glowLevel) : 0.0
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 18 }
    }

    // hover পটভূমি
    Rectangle {
        anchors.fill: parent
        radius: 12
        color: Theme.glassHover
        opacity: (!root.active && hover.hovered) ? 1.0 : 0.0
        Behavior on opacity { NumberAnimation { duration: Theme.animFast } }
    }

    // সক্রিয় পটভূমি
    Rectangle {
        anchors.fill: parent
        radius: 12
        opacity: root.active ? 1.0 : 0.0
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        border.width: 1
        border.color: Theme.accentEdge
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Theme.buttonTop }
            GradientStop { position: 1.0; color: Theme.buttonBottom }
        }
    }

    Row {
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: parent.left
        anchors.leftMargin: 14 + ((hover.hovered && !root.active && Theme.animations) ? 4 : 0)
        spacing: 12
        Behavior on anchors.leftMargin { NumberAnimation { duration: Theme.animFast } }

        SvgIcon {
            anchors.verticalCenter: parent.verticalCenter
            name: root.icon
            size: 20
            color: root.active ? Theme.textOnGold : Theme.accentText
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: root.label
            color: root.active ? Theme.textOnGold : Theme.text
            font.pixelSize: 14
            font.weight: root.active ? Font.Bold : Font.Normal
        }
    }

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: root.clicked() }
}
