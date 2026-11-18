// ঘড়ি উইজেটের ভেতরের অংশ: ডিজিটাল সময়, দিন ও তারিখ (বাংলায় বাংলা সংখ্যা)।
// আকার বদলালে লেখার মাপও অনুপাতে বদলায়।
import QtQuick
import "../themes"

Item {
    id: root
    property var options: ({})
    property color accent: Theme.accent
    property bool live: true

    readonly property bool hour24: options.hour24 === true
    readonly property bool showSeconds: options.showSeconds === true
    readonly property bool showDate: options.showDate !== false
    readonly property var locale: Qt.locale(App.language === "bn" ? "bn_IN" : "en_US")

    property date now: new Date()
    Timer {
        interval: root.showSeconds ? 1000 : 5000
        running: root.live && root.visible
        repeat: true
        triggeredOnStart: true
        onTriggered: root.now = new Date()
    }

    Column {
        anchors.centerIn: parent
        spacing: Math.max(2, root.height * 0.03)

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: root.height * 0.04
            Text {
                id: timeText
                text: root.now.toLocaleTimeString(root.locale,
                        (root.hour24 ? "HH:mm" : "hh:mm") + (root.showSeconds ? ":ss" : ""))
                color: Theme.text
                font.pixelSize: Math.max(18, Math.min(root.height * (root.showDate ? 0.42 : 0.55), root.width * (root.showSeconds ? 0.17 : 0.24)))
                font.weight: Font.Bold
            }
            Text {
                visible: !root.hour24
                anchors.baseline: timeText.baseline
                text: root.now.toLocaleTimeString(Qt.locale("en_US"), "AP")
                color: root.accent
                font.pixelSize: timeText.font.pixelSize * 0.36
                font.weight: Font.Bold
            }
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.showDate
            width: Math.min(root.width * 0.55, dateText.implicitWidth)
            height: 2
            radius: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.5; color: root.accent }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }

        Text {
            id: dateText
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.showDate
            text: root.now.toLocaleDateString(root.locale, "dddd, d MMMM yyyy")
            color: Theme.textMuted
            font.pixelSize: Math.max(11, Math.min(root.height * 0.12, root.width * 0.055))
        }
    }
}
