// গ্যালারির একটি ছবি: thumbnail, রেজোলিউশন ব্যাজ, প্রিয় (⭐), "বর্তমান" চিহ্ন।
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root
    property string title: ""
    property string thumbUrl: ""
    property string resolution: "hd"
    property bool favorite: false
    property bool isCurrent: false
    property bool selected: false
    signal clicked()
    signal doubleClicked()
    signal favoriteClicked()

    readonly property bool hovered: hover.hovered

    function resolutionColor(code) {
        switch (code) {
        case "4k": return "#FFB800"
        case "2k": return "#9B5CFF"
        case "fhd": return "#38BDF8"
        case "hd": return "#64748B"
        default: return "#EF4444"
        }
    }

    scale: Theme.animations && hovered ? 1.03 : 1.0
    Behavior on scale { NumberAnimation { duration: Theme.animFast; easing.type: Easing.OutCubic } }

    // নির্বাচিত/hover গ্লো
    Rectangle {
        anchors.fill: parent
        radius: 14
        color: "transparent"
        border.width: 3
        border.color: Theme.gold
        visible: !Theme.performance
        opacity: root.selected ? 0.9 : (root.hovered ? 0.5 : 0.0)
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 20 }
    }

    Rectangle {
        anchors.fill: parent
        radius: 14
        color: Theme.glassInput
        border.width: root.selected ? 2 : 1
        border.color: root.selected ? Theme.gold : (root.hovered ? Theme.borderHover : Theme.border)
    }

    RoundedImage {
        id: thumb
        anchors.fill: parent
        anchors.margins: 3
        radius: 11
        source: root.thumbUrl
    }

    // লোড হওয়ার সময়
    SvgIcon {
        anchors.centerIn: parent
        visible: thumb.status !== Image.Ready
        name: "image"
        size: 30
        color: Theme.textMuted
        opacity: 0.6
    }

    // নিচে নামের জন্য অন্ধকার গ্রেডিয়েন্ট
    Rectangle {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 3 }
        height: parent.height * 0.5
        radius: 11
        gradient: Gradient {
            GradientStop { position: 0.0; color: "transparent" }
            GradientStop { position: 1.0; color: Qt.rgba(0, 0, 0, 0.72) }
        }
    }
    Text {
        anchors { left: parent.left; right: currentBadge.visible ? currentBadge.left : parent.right; bottom: parent.bottom
                  leftMargin: 12; rightMargin: 8; bottomMargin: 9 }
        text: root.title
        color: "#FFFFFF"
        font.pixelSize: 12
        font.weight: Font.DemiBold
        elide: Text.ElideRight
    }

    // রেজোলিউশন ব্যাজ
    Rectangle {
        anchors { top: parent.top; left: parent.left; margins: 9 }
        width: resText.implicitWidth + 14
        height: 20
        radius: 10
        color: root.resolutionColor(root.resolution)
        Text {
            id: resText
            anchors.centerIn: parent
            text: App.strings["res_" + root.resolution]
            color: root.resolution === "4k" ? "#2A1A00" : "#FFFFFF"
            font.pixelSize: 10
            font.weight: Font.Bold
        }
    }

    // "বর্তমান" ব্যাজ
    Rectangle {
        id: currentBadge
        visible: root.isCurrent
        anchors { bottom: parent.bottom; right: parent.right; margins: 8 }
        width: curRow.implicitWidth + 14
        height: 22
        radius: 11
        color: "#16A34A"
        Row {
            id: curRow
            anchors.centerIn: parent
            spacing: 4
            SvgIcon { anchors.verticalCenter: parent.verticalCenter; name: "check"; size: 12; color: "#FFFFFF" }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: App.strings.wp_current_badge
                color: "#FFFFFF"
                font.pixelSize: 10
                font.weight: Font.Bold
            }
        }
    }

    HoverHandler { id: hover }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
        onDoubleClicked: root.doubleClicked()
    }

    // প্রিয় বাটন (তারকা)
    Rectangle {
        anchors { top: parent.top; right: parent.right; margins: 7 }
        width: 30
        height: 30
        radius: 15
        visible: root.favorite || root.hovered
        color: starArea.containsMouse ? Qt.rgba(0, 0, 0, 0.65) : Qt.rgba(0, 0, 0, 0.42)
        SvgIcon {
            anchors.centerIn: parent
            name: root.favorite ? "star-filled" : "star"
            size: 17
            color: root.favorite ? "#FFC21A" : "#FFFFFF"
        }
        MouseArea {
            id: starArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.favoriteClicked()
        }
    }
}
