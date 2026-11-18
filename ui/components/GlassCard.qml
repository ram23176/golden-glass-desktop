// 3D Golden Glass কার্ড — পুরো অ্যাপের মূল বিল্ডিং ব্লক।
//   GlassCard { hoverable: true; onClicked: ...; Text { ... } }
// - স্বচ্ছ কাচের রং, উপরে আলোর ঝলক (sheen), সোনালি বর্ডার
// - চারপাশে সোনালি নিয়ন গ্লো (Performance Mode-এ বন্ধ)
// - hoverable হলে মাউস রাখলে বড় হয়, গ্লো বাড়ে, ক্লিক করা যায়
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root

    default property alias content: contentArea.data
    property int radius: Theme.radius
    property int padding: 18
    property bool hoverable: false
    property bool glow: true
    property color glowColor: Theme.glowColor
    property real glowIdle: 0.30
    property real glowHover: 0.85
    property color fillColor: (hoverable && hovered) ? Theme.glassHover : Theme.glass

    readonly property bool hovered: hoverHandler.hovered
    readonly property bool pressed: tapHandler.pressed
    signal clicked()

    scale: !hoverable || !Theme.animations ? 1.0 : (pressed ? 0.98 : (hovered ? 1.02 : 1.0))
    Behavior on scale { NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutCubic } }

    // ---- নিয়ন গ্লো: একটি সোনালি বর্ডারকে ব্লার করে চারপাশে আলো ----
    Rectangle {
        id: glowSource
        anchors.fill: parent
        radius: root.radius
        color: "transparent"
        border.width: 3
        border.color: root.glowColor
        visible: root.glow && Theme.glowLevel > 0
        opacity: ((root.hoverable && root.hovered) ? root.glowHover : root.glowIdle) * Math.min(1.0, Theme.glowLevel)
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect {
            blurEnabled: true
            blur: 1.0
            blurMax: 24
            autoPaddingEnabled: true
        }
    }

    // ---- কাচের দেহ ----
    Rectangle {
        id: body
        anchors.fill: parent
        radius: root.radius
        color: root.fillColor
        border.width: 1
        border.color: (root.hoverable && root.hovered) ? Theme.borderHover : Theme.border
        Behavior on color { ColorAnimation { duration: Theme.animFast } }
    }

    // উপরের অর্ধেকে আলোর ঝলক (3D কাচের অনুভূতি)
    Rectangle {
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: 1 }
        height: parent.height * 0.5
        radius: root.radius
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.sheen }
            GradientStop { position: 1.0; color: "transparent" }
        }
    }

    // উপরের কিনারায় সরু সোনালি আলো-রেখা
    Rectangle {
        anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 0.5 }
        width: Math.max(0, parent.width - root.radius * 2)
        height: 1.2
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: "transparent" }
            GradientStop { position: 0.5; color: Theme.alpha(Theme.accentLight, (root.hoverable && root.hovered) ? 1.0 : 0.7) }
            GradientStop { position: 1.0; color: "transparent" }
        }
    }

    Item {
        id: contentArea
        anchors.fill: parent
        anchors.margins: root.padding
    }

    HoverHandler {
        id: hoverHandler
        cursorShape: root.hoverable ? Qt.PointingHandCursor : Qt.ArrowCursor
    }
    TapHandler {
        id: tapHandler
        enabled: root.hoverable
        onTapped: root.clicked()
    }
}
