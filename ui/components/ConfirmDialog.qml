// নিশ্চিতকরণ ডায়ালগ (মুছে ফেলার আগে ইত্যাদি)।
//   ConfirmDialog { id: d; title: "..."; message: "..."; confirmText: "মুছুন"; onConfirmed: ... }
//   d.open()
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"

Popup {
    id: root
    property string title: ""
    property string message: ""
    property string confirmText: "OK"
    property string cancelText: App.strings.btn_cancel
    property string icon: "trash"
    signal confirmed()

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: 460
    padding: 0
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
    background: Item {}

    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.animNormal }
        NumberAnimation { property: "scale"; from: 0.92; to: 1; duration: Theme.animNormal; easing.type: Easing.OutBack }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.animFast }
    }

    contentItem: GlassCard {
        implicitHeight: col.implicitHeight + padding * 2
        radius: Theme.radiusLarge
        padding: 26
        fillColor: Theme.popupFill
        glowIdle: 0.6

        ColumnLayout {
            id: col
            width: parent.width
            spacing: 14

            RowLayout {
                spacing: 14
                IconBadge { icon: root.icon; size: 42; colorA: "#FF6B6B"; colorB: "#DC2626" }
                Text {
                    Layout.fillWidth: true
                    text: root.title
                    color: Theme.text
                    font.pixelSize: 18
                    font.weight: Font.Bold
                    wrapMode: Text.WordWrap
                }
            }
            Text {
                Layout.fillWidth: true
                text: root.message
                color: Theme.textMuted
                font.pixelSize: 14
                wrapMode: Text.WordWrap
                lineHeight: 1.2
            }
            RowLayout {
                Layout.topMargin: 6
                spacing: 10
                Item { Layout.fillWidth: true }
                GlowButton { text: root.cancelText; primary: false; onClicked: root.close() }
                GlowButton {
                    text: root.confirmText
                    icon: root.icon
                    onClicked: {
                        root.close()
                        root.confirmed()
                    }
                }
            }
        }
    }
}
