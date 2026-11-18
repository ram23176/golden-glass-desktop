// নিচে ছোট বার্তা দেখায়, কয়েক সেকেন্ড পর নিজে থেকে মিলিয়ে যায়।
//   toast.show("সংরক্ষিত হয়েছে")
import QtQuick
import "../themes"

GlassCard {
    id: root
    property string message: ""

    function show(msg) {
        message = msg
        opacity = 1
        hideTimer.restart()
    }

    width: Math.min(label.implicitWidth + 64, 520)
    height: 50
    radius: 25
    padding: 0
    fillColor: Theme.glassStrong
    glowIdle: 0.6
    opacity: 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }

    Row {
        anchors.centerIn: parent
        spacing: 10
        SvgIcon { anchors.verticalCenter: parent.verticalCenter; name: "info"; size: 18; color: Theme.accentText }
        Text {
            id: label
            anchors.verticalCenter: parent.verticalCenter
            text: root.message
            color: Theme.text
            font.pixelSize: 14
        }
    }

    Timer {
        id: hideTimer
        interval: 2600
        onTriggered: root.opacity = 0
    }
}
