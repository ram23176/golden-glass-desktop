// অ্যানিমেটেড বাটন।  primary: true = সোনালি গ্রেডিয়েন্ট, false = কাচের বাটন
//   GlowButton { text: "Apply"; icon: "check"; onClicked: ... }
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root
    property string text: ""
    property string icon: ""
    property bool primary: true
    property int fontSize: 14
    readonly property bool hovered: hover.hovered
    signal clicked()

    implicitWidth: row.implicitWidth + 40
    implicitHeight: 42
    scale: !Theme.animations ? 1.0 : (tap.pressed ? 0.95 : (hovered ? 1.04 : 1.0))
    Behavior on scale { NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutBack } }

    // গ্লো (primary)
    Rectangle {
        anchors.fill: parent
        anchors.margins: 3
        radius: height / 2
        color: Theme.glowColor
        visible: root.primary && Theme.glowLevel > 0
        opacity: (root.hovered ? 0.85 : 0.45) * Math.min(1.0, Theme.glowLevel)
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 20 }
    }

    // primary পটভূমি
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        visible: root.primary
        border.width: 1
        border.color: Theme.accentEdge
        gradient: Gradient {
            GradientStop { position: 0.0; color: root.hovered ? Qt.lighter(Theme.buttonTop, 1.12) : Theme.buttonTop }
            GradientStop { position: 1.0; color: root.hovered ? Qt.lighter(Theme.buttonBottom, 1.1) : Theme.buttonBottom }
        }
    }

    // secondary (কাচ) পটভূমি
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        visible: !root.primary
        color: root.hovered ? Theme.glassHover : Theme.glass
        border.width: 1
        border.color: root.hovered ? Theme.borderHover : Theme.border
    }

    Row {
        id: row
        anchors.centerIn: parent
        spacing: 8
        SvgIcon {
            anchors.verticalCenter: parent.verticalCenter
            visible: root.icon.length > 0
            name: root.icon
            size: 18
            color: root.primary ? Theme.textOnGold : Theme.text
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: root.text
            color: root.primary ? Theme.textOnGold : Theme.text
            font.pixelSize: root.fontSize
            font.weight: Font.DemiBold
        }
    }

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { id: tap; onTapped: root.clicked() }
}
