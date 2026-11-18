// একটি থিমের ছোট নমুনা ছবি (সাইডবার, হেডার, কার্ড, বাটন) — প্রয়োগের আগে দেখতে কেমন হবে।
//   ThemeMiniPreview { p: modelData.preview }
import QtQuick

Rectangle {
    id: root
    property var p: ({})

    radius: 12
    clip: true
    gradient: Gradient {
        GradientStop { position: 0.0; color: root.p.bgGradA || "#2A1640" }
        GradientStop { position: 1.0; color: root.p.bgGradC || "#5A2A10" }
    }
    border.width: 1
    border.color: root.p.borderHover || "#80FFB800"

    // আবরণ
    Rectangle {
        anchors.fill: parent
        radius: parent.radius
        color: root.p.overlayBottom || "#C014101F"
    }

    // সাইডবার
    Rectangle {
        id: side
        x: 8; y: 8
        width: parent.width * 0.27
        height: parent.height - 16
        radius: 8
        color: root.p.glass || "#99261C30"
        border.width: 1
        border.color: root.p.border || "#4DFFBF4D"
        Column {
            anchors.fill: parent
            anchors.margins: 6
            spacing: 5
            Rectangle {
                width: parent.width; height: 9; radius: 4.5
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: root.p.buttonTop || "#FFC21A" }
                    GradientStop { position: 1.0; color: root.p.buttonBottom || "#FF8C00" }
                }
            }
            Repeater {
                model: 4
                Rectangle { width: parent.width * 0.8; height: 4; radius: 2; color: root.p.textMuted || "#CDBBA5"; opacity: 0.6 }
            }
        }
    }

    // হেডার
    Rectangle {
        x: side.x + side.width + 6; y: 8
        width: parent.width - x - 8
        height: 14
        radius: 7
        color: root.p.glass || "#99261C30"
        border.width: 1
        border.color: root.p.border || "#4DFFBF4D"
    }

    // দুটি কার্ড
    Row {
        x: side.x + side.width + 6
        y: 28
        spacing: 6
        Repeater {
            model: 2
            Rectangle {
                id: card
                required property int index
                width: (root.width - side.width - 28) / 2
                height: root.height - 64
                radius: 8
                color: root.p.glass || "#99261C30"
                border.width: index === 0 ? 1.5 : 1
                border.color: index === 0 ? (root.p.glow || "#FFB800") : (root.p.border || "#4DFFBF4D")
                Rectangle {
                    x: 6; y: 6; width: 12; height: 12; radius: 4
                    color: card.index === 0 ? (root.p.accent || "#FFB800") : (root.p.accent2 || "#FF8C00")
                }
                Column {
                    x: 6; y: 24
                    spacing: 4
                    Rectangle { width: card.width * 0.7; height: 4; radius: 2; color: root.p.text || "#FFF7E8" }
                    Rectangle { width: card.width * 0.5; height: 4; radius: 2; color: root.p.textMuted || "#CDBBA5"; opacity: 0.7 }
                }
            }
        }
    }

    // বাটন
    Rectangle {
        x: side.x + side.width + 6
        y: parent.height - 30
        width: 58
        height: 18
        radius: 9
        gradient: Gradient {
            GradientStop { position: 0.0; color: root.p.buttonTop || "#FFC21A" }
            GradientStop { position: 1.0; color: root.p.buttonBottom || "#FF8C00" }
        }
        Rectangle { anchors.centerIn: parent; width: 30; height: 4; radius: 2; color: root.p.onAccent || "#2A1A00" }
    }
}
