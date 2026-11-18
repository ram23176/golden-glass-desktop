// শর্টকাট উইজেটের ভেতরের অংশ: পছন্দের সফটওয়্যার/ফোল্ডারের টাইল — ক্লিক করলে খোলে।
import QtQuick
import QtQuick.Controls
import "../themes"
import "../components"

Item {
    id: root
    property color accent: Theme.accent
    property bool interactive: true

    // সব শর্টকাট যেন উইজেটের ভেতরে এঁটে যায়: কত কলামে সাজালে টাইল সবচেয়ে বড় হয় তা হিসাব
    readonly property var layoutInfo: {
        var n = Math.max(1, Widgets.shortcuts.length)
        var best = { cols: 1, tile: 0 }
        for (var c = 1; c <= n; c++) {
            var rows = Math.ceil(n / c)
            var t = Math.min(width / c, height / rows, 96)
            if (t > best.tile) best = { cols: c, tile: t }
        }
        return best
    }
    readonly property int columns: layoutInfo.cols
    readonly property int tile: Math.max(44, Math.floor(layoutInfo.tile))

    Text {
        anchors.centerIn: parent
        width: parent.width - 20
        visible: Widgets.shortcuts.length === 0
        text: App.strings.sc_empty
        color: Theme.textMuted
        font.pixelSize: 12
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
    }

    Flickable {
        anchors.fill: parent
        contentHeight: grid.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: contentHeight > height

        Grid {
            id: grid
            width: parent.width
            columns: root.columns
            spacing: 0

            Repeater {
                model: Widgets.shortcuts
                delegate: Item {
                    id: tileItem
                    required property var modelData
                    width: root.width / root.columns
                    height: root.tile

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 4
                        radius: 12
                        color: hover.hovered ? Theme.alpha(root.accent, 0.22) : Theme.glassInput
                        border.width: 1
                        border.color: hover.hovered ? root.accent : Theme.border
                        scale: tap.pressed ? 0.93 : 1.0
                        Behavior on scale { NumberAnimation { duration: 90 } }

                        Image {
                            id: icon
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: parent.height * 0.12
                            width: parent.height * 0.44
                            height: width
                            visible: !tileItem.modelData.isUri && status === Image.Ready
                            source: tileItem.modelData.iconUrl
                            sourceSize: Qt.size(64, 64)
                            asynchronous: true
                            smooth: true
                        }
                        SvgIcon {
                            anchors.centerIn: icon
                            visible: !icon.visible
                            name: tileItem.modelData.isUri ? "settings" : "grid"
                            size: icon.width * 0.8
                            color: root.accent
                        }
                        Text {
                            anchors { bottom: parent.bottom; bottomMargin: parent.height * 0.08; horizontalCenter: parent.horizontalCenter }
                            width: parent.width - 6
                            text: tileItem.modelData.name
                            color: tileItem.modelData.exists ? Theme.text : Theme.red
                            font.pixelSize: Math.max(9, parent.height * 0.15)
                            horizontalAlignment: Text.AlignHCenter
                            elide: Text.ElideRight
                        }
                    }
                    HoverHandler { id: hover; enabled: root.interactive; cursorShape: Qt.PointingHandCursor }
                    TapHandler {
                        id: tap
                        enabled: root.interactive
                        onTapped: Widgets.launch(tileItem.modelData.id)
                    }
                    ToolTip.visible: hover.hovered
                    ToolTip.text: tileItem.modelData.target
                    ToolTip.delay: 900
                }
            }
        }
    }
}
