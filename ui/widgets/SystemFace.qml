// সিস্টেম মনিটর উইজেটের ভেতরের অংশ: CPU, RAM, ডিস্ক, ব্যাটারি, নেটওয়ার্ক (প্রতি ২ সেকেন্ডে)।
import QtQuick
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root
    property var options: ({})
    property color accent: Theme.accent

    component Metric: RowLayout {
        id: m
        property string icon: ""
        property string label: ""
        property string value: ""
        property real percent: -1
        property color barColor: root.accent
        Layout.fillWidth: true
        spacing: 8
        SvgIcon { name: m.icon; size: 16; color: root.accent }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            RowLayout {
                Layout.fillWidth: true
                Text { Layout.fillWidth: true; text: m.label; color: Theme.textMuted; font.pixelSize: 11; elide: Text.ElideRight }
                Text { text: m.value; color: Theme.text; font.pixelSize: 12; font.weight: Font.Bold }
            }
            GlassProgressBar {
                Layout.fillWidth: true
                visible: m.percent >= 0
                implicitHeight: 5
                value: m.percent
                barColor: m.barColor
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Math.max(4, (root.height - 5 * 30) / 6)

        Metric {
            visible: root.options.cpu !== false
            icon: "cpu"
            label: App.strings.sys_cpu
            value: Math.round(SystemMonitor.cpuPercent) + "%"
            percent: SystemMonitor.cpuPercent
        }
        Metric {
            visible: root.options.ram !== false
            icon: "ram"
            label: App.strings.sys_ram
            value: SystemMonitor.ramText
            percent: SystemMonitor.ramPercent
        }
        Metric {
            visible: root.options.disk !== false
            icon: "disk"
            label: App.strings.sys_disk + " (" + SystemMonitor.diskLabel + ")"
            value: Math.round(SystemMonitor.diskPercent) + "%"
            percent: SystemMonitor.diskPercent
            barColor: {
                var free = 100 - SystemMonitor.diskPercent
                var band = free >= 50 ? "good" : free >= 20 ? "warn" : free >= 10 ? "low" : "critical"
                return Drives.bandColors[band] || root.accent
            }
        }
        Metric {
            visible: root.options.battery !== false && SystemMonitor.hasBattery
            icon: SystemMonitor.batteryPlugged ? "battery-charging" : "battery"
            label: App.strings.sys_battery
            value: Math.round(SystemMonitor.batteryPercent) + "%"
            percent: SystemMonitor.batteryPercent
            barColor: Theme.usageColor(100 - SystemMonitor.batteryPercent)
        }
        Metric {
            visible: root.options.network !== false
            icon: SystemMonitor.netConnected ? "wifi" : "wifi-off"
            label: App.strings.sys_network
            value: "↓ " + SystemMonitor.netDownText + "  ↑ " + SystemMonitor.netUpText
        }
        Item { Layout.fillHeight: true }
    }
}
