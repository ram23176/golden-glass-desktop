// ডেস্কটপ উইজেটের স্বচ্ছ উইন্ডো (ঘড়ি / সিস্টেম মনিটর / শর্টকাট সবগুলো এটি ব্যবহার করে)।
//
// - Qt.Tool: Taskbar ও Alt+Tab-এ দেখা যায় না
// - WindowDoesNotAcceptFocus: ক্লিক করলে আপনার চলমান কাজের Focus কেড়ে নেয় না
// - Always on Top বন্ধ থাকলে StaysOnBottom: অন্য সব উইন্ডোর পেছনে, ডেস্কটপের ওপর থাকে
// - টেনে সরানো, কোণা টেনে আকার বদলানো; জায়গা ও আকার নিজে থেকেই সংরক্ষিত হয়
import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import "../themes"
import "../components"

Window {
    id: win

    property string widgetId: ""
    property string label: ""
    default property alias content: body.data

    readonly property var cfg: Widgets.config[widgetId] || ({})
    readonly property color accent: (cfg.color && cfg.color.length > 0) ? cfg.color : Theme.accent
    readonly property bool locked: cfg.locked === true
    readonly property bool hovered: hover.hovered

    transientParent: null          // মূল উইন্ডো লুকালেও উইজেট থাকবে
    color: "transparent"
    title: "Golden Glass — " + label
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus
           | (cfg.alwaysOnTop ? Qt.WindowStaysOnTopHint : Qt.WindowStaysOnBottomHint)
    visible: cfg.enabled === true
    minimumWidth: cfg.minWidth || 160
    minimumHeight: cfg.minHeight || 90

    function applyGeometry() {
        if (cfg.x !== undefined && cfg.x !== null) {
            x = cfg.x
            y = cfg.y
        }
        width = cfg.width || 300
        height = cfg.height || 160
    }
    Component.onCompleted: applyGeometry()
    Connections {
        target: Widgets
        function onGeometryReset(id) { if (id === win.widgetId) win.applyGeometry() }
    }

    // সরানো/আকার বদলানো শেষ হওয়ার একটু পরে সংরক্ষণ (প্রতিটি পিক্সেলে নয়)
    onXChanged: saveTimer.restart()
    onYChanged: saveTimer.restart()
    onWidthChanged: saveTimer.restart()
    onHeightChanged: saveTimer.restart()
    Timer {
        id: saveTimer
        interval: 600
        onTriggered: if (win.visible) Widgets.saveGeometry(win.widgetId, win.x, win.y, win.width, win.height)
    }

    // ছোট গোল বাটন (টুলবারে)
    component TinyButton: Rectangle {
        id: tb
        property string icon: ""
        property string tip: ""
        property bool on: false
        property bool danger: false
        signal clicked()
        width: 26; height: 26; radius: 13
        color: tbHover.hovered ? (danger ? "#E81123" : Theme.alpha(win.accent, 0.35))
                               : (on ? Theme.alpha(win.accent, 0.30) : Theme.alpha(Theme.background, 0.75))
        border.width: 1
        border.color: on ? win.accent : Theme.border
        SvgIcon {
            anchors.centerIn: parent
            name: tb.icon
            size: 14
            color: (tbHover.hovered && tb.danger) ? "#FFFFFF" : (tb.on ? win.accent : Theme.text)
        }
        HoverHandler { id: tbHover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: tb.clicked() }
        ToolTip.visible: tbHover.hovered
        ToolTip.text: tb.tip
        ToolTip.delay: 500
    }

    // ---- গ্লো ----
    Rectangle {
        anchors.fill: card
        radius: card.radius
        color: "transparent"
        border.width: 3
        border.color: win.accent
        visible: Theme.glowLevel > 0
        opacity: (win.hovered ? 0.8 : 0.3) * Math.min(1.0, Theme.glowLevel)
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 18 }
    }

    // ---- কাচের কার্ড ----
    Rectangle {
        id: card
        anchors.fill: parent
        anchors.margins: 10                    // গ্লো দেখানোর জায়গা
        radius: Theme.radius
        color: Theme.alpha(Theme.background, win.cfg.opacity !== undefined ? win.cfg.opacity : 0.75)
        border.width: 1
        border.color: win.hovered ? Theme.alpha(win.accent, 0.8) : Theme.border

        Rectangle {
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 1 }
            height: parent.height * 0.45
            radius: parent.radius
            gradient: Gradient {
                GradientStop { position: 0.0; color: Theme.sheen }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        Item {
            id: body
            anchors.fill: parent
            anchors.margins: 14
        }

        // টেনে সরানো (লক না থাকলে)
        DragHandler {
            target: null
            enabled: !win.locked
            onActiveChanged: if (active) win.startSystemMove()
        }
    }

    // ---- মাউস রাখলে টুলবার ----
    Row {
        anchors { top: card.top; right: card.right; margins: 6 }
        spacing: 4
        visible: win.hovered
        z: 10
        TinyButton {
            icon: win.locked ? "lock" : "unlock"
            on: win.locked
            tip: win.locked ? App.strings.wg_unlock : App.strings.wg_lock
            onClicked: Widgets.setValue(win.widgetId, "locked", !win.locked)
        }
        TinyButton {
            icon: "pin"
            on: win.cfg.alwaysOnTop === true
            tip: App.strings.wg_on_top
            onClicked: Widgets.setValue(win.widgetId, "alwaysOnTop", !(win.cfg.alwaysOnTop === true))
        }
        TinyButton {
            icon: "settings"
            tip: App.strings.wg_settings
            onClicked: Widgets.openSettings(win.widgetId)
        }
        TinyButton {
            icon: "close"
            danger: true
            tip: App.strings.wg_hide
            onClicked: Widgets.setEnabled(win.widgetId, false)
        }
    }

    // ---- কোণা টেনে আকার বদলানো ----
    Item {
        anchors { right: card.right; bottom: card.bottom; margins: 2 }
        width: 22; height: 22
        visible: win.hovered && !win.locked
        z: 10
        Canvas {
            id: grip
            anchors.fill: parent
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = win.accent
                ctx.lineWidth = 2
                ctx.lineCap = "round"
                for (var i = 0; i < 3; i++) {
                    ctx.beginPath()
                    ctx.moveTo(width - 4 - i * 5, height - 3)
                    ctx.lineTo(width - 3, height - 4 - i * 5)
                    ctx.stroke()
                }
            }
            Connections { target: win; function onAccentChanged() { grip.requestPaint() } }
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.SizeFDiagCursor
            onPressed: win.startSystemResize(Qt.RightEdge | Qt.BottomEdge)
        }
    }

    HoverHandler { id: hover }
}
