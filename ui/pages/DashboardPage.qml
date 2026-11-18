// 🏠 Dashboard — Welcome Banner, Quick Access ও লাইভ System Information।
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Flickable {
    id: root
    signal navigateRequested(string key)

    contentWidth: width
    contentHeight: column.implicitHeight + 8
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    // প্রতি সেকেন্ডে ঘড়ি আপডেট
    property date now: new Date()
    onVisibleChanged: if (visible) now = new Date()   // লুকানো থাকার সময় ঘড়ি থেমে থাকে
    Timer {
        interval: 1000
        running: root.visible
        repeat: true
        onTriggered: root.now = new Date()
    }
    readonly property var locale: Qt.locale(App.language === "bn" ? "bn_IN" : "en_US")

    // ছোট গোল "চিপ" (থিম, ঘড়ি)
    component Chip: Rectangle {
        id: chip
        property string icon: ""
        property string text: ""
        width: chipRow.implicitWidth + 24
        height: 32
        radius: 16
        color: Theme.glassInput
        border.width: 1
        border.color: Theme.border
        Row {
            id: chipRow
            anchors.centerIn: parent
            spacing: 8
            SvgIcon { anchors.verticalCenter: parent.verticalCenter; name: chip.icon; size: 16; color: Theme.accentText }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: chip.text
                color: Theme.text
                font.pixelSize: 13
            }
        }
    }

    ColumnLayout {
        id: column
        width: root.width - 4
        spacing: 18

        // ================= Welcome Banner =================
        GlassCard {
            Layout.fillWidth: true
            Layout.preferredHeight: 236
            radius: Theme.radiusLarge
            padding: 26
            glowIdle: 0.45

            RowLayout {
                anchors.fill: parent
                spacing: 26

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 6

                    Text {
                        text: App.strings.welcome_title
                        color: Theme.accentText
                        font.pixelSize: 20
                        font.weight: Font.Bold
                    }
                    Text {
                        text: App.appName
                        color: Theme.text
                        font.pixelSize: 34
                        font.weight: Font.Black
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                    Text {
                        text: App.strings.welcome_subtitle
                        color: Theme.textMuted
                        font.pixelSize: 15
                        wrapMode: Text.WordWrap
                        Layout.fillWidth: true
                    }

                    Flow {
                        Layout.fillWidth: true
                        Layout.topMargin: 6
                        spacing: 10
                        Chip { icon: "palette"; text: App.strings.current_theme + ": " + Themes.activeName }
                        Chip {
                            icon: "clock"
                            text: root.now.toLocaleTimeString(root.locale, "hh:mm AP") + "  ·  "
                                  + root.now.toLocaleDateString(root.locale, "ddd, d MMM yyyy")
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Row {
                        spacing: 12
                        GlowButton {
                            text: App.strings.btn_change_wallpaper
                            icon: "image"
                            onClicked: root.navigateRequested("nav_wallpapers")
                        }
                        GlowButton {
                            text: App.strings.btn_change_theme
                            icon: "palette"
                            primary: false
                            onClicked: root.navigateRequested("nav_themes")
                        }
                    }
                }

                // ---- বর্তমান ওয়ালপেপার প্রিভিউ ----
                Item {
                    Layout.preferredWidth: Math.min(330, root.width * 0.34)
                    Layout.fillHeight: true

                    Rectangle {
                        anchors.fill: parent
                        radius: 18
                        color: Theme.glassInput
                        border.width: 2
                        border.color: Theme.alpha(Theme.accent, 0.75)
                    }
                    RoundedImage {
                        id: preview
                        anchors.fill: parent
                        anchors.margins: 4
                        radius: 14
                        source: App.wallpaperSource
                        sourceSize.width: 720
                        cache: false
                    }
                    Column {
                        anchors.centerIn: parent
                        spacing: 8
                        visible: preview.status !== Image.Ready
                        SvgIcon { anchors.horizontalCenter: parent.horizontalCenter; name: "image"; size: 36; color: Theme.textMuted }
                        Text { text: App.strings.no_wallpaper; color: Theme.textMuted; font.pixelSize: 13 }
                    }
                    // অটো ওয়ালপেপারের অবস্থা — ক্লিক করলে ওয়ালপেপার পেজ
                    Rectangle {
                        anchors { top: parent.top; left: parent.left; margins: 12 }
                        width: autoRow.implicitWidth + 20
                        height: 28
                        radius: 14
                        color: Wallpapers.autoEnabled && !Wallpapers.paused ? Theme.alpha(Theme.accent, 0.92)
                                                                            : Qt.rgba(0.08, 0.06, 0.12, 0.72)
                        border.width: 1
                        border.color: Theme.accentEdge
                        Row {
                            id: autoRow
                            anchors.centerIn: parent
                            spacing: 6
                            readonly property bool running: Wallpapers.autoEnabled && !Wallpapers.paused
                            SvgIcon {
                                anchors.verticalCenter: parent.verticalCenter
                                name: "timer"
                                size: 14
                                color: autoRow.running ? Theme.onAccent : "#FFF7E8"
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                color: autoRow.running ? Theme.onAccent : "#FFF7E8"
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                text: {
                                    if (!Wallpapers.autoEnabled) return App.strings.dash_auto_off
                                    if (Wallpapers.paused) return App.strings.dash_auto_paused
                                    var s = Math.max(0, Math.round((Wallpapers.nextChangeAt - root.now.getTime()) / 1000))
                                    var m = Math.floor(s / 60), sec = s % 60
                                    return App.strings.dash_auto_on.arg(m + ":" + (sec < 10 ? "0" : "") + sec)
                                }
                            }
                        }
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                        TapHandler { onTapped: root.navigateRequested("nav_wallpapers") }
                    }

                    Rectangle {
                        anchors.bottom: parent.bottom
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottomMargin: 12
                        width: wpLabel.implicitWidth + 24
                        height: 28
                        radius: 14
                        color: Qt.rgba(0.08, 0.06, 0.12, 0.72)
                        border.width: 1
                        border.color: Theme.alpha(Theme.accent, 0.6)
                        Text {
                            id: wpLabel
                            anchors.centerIn: parent
                            text: App.strings.current_wallpaper
                            color: "#FFF7E8"
                            font.pixelSize: 12
                            font.weight: Font.DemiBold
                        }
                    }
                }
            }
        }

        // ================= Quick Access =================
        SectionHeader { icon: "grid"; text: App.strings.section_quick_access }

        GridLayout {
            Layout.fillWidth: true
            columns: root.width >= 1250 ? 6 : 3
            columnSpacing: Theme.spacing
            rowSpacing: Theme.spacing

            Repeater {
                model: [
                    { key: "nav_wallpapers",    icon: "image",    t: "qa_wallpaper", d: "qa_wallpaper_desc", a: "#FF4FA3", b: "#C026D3" },
                    { key: "nav_themes",        icon: "palette",  t: "qa_theme",     d: "qa_theme_desc",     a: Theme.accent, b: Theme.accent2 },
                    { key: "nav_folder_color",  icon: "folder",   t: "qa_folder",    d: "qa_folder_desc",    a: "#38BDF8", b: "#2563EB" },
                    { key: "nav_drive_monitor", icon: "drive",    t: "qa_drive",     d: "qa_drive_desc",     a: "#22C55E", b: "#15803D" },
                    { key: "nav_widgets",       icon: "widgets",  t: "qa_widgets",   d: "qa_widgets_desc",   a: "#9B5CFF", b: "#6D28D9" },
                    { key: "nav_settings",      icon: "settings", t: "qa_settings",  d: "qa_settings_desc",  a: "#94A3B8", b: "#475569" }
                ]
                delegate: QuickAccessCard {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    icon: modelData.icon
                    title: App.strings[modelData.t]
                    subtitle: App.strings[modelData.d]
                    colorA: modelData.a
                    colorB: modelData.b
                    onClicked: root.navigateRequested(modelData.key)
                }
            }
        }

        // ================= System Information =================
        SectionHeader { icon: "activity"; text: App.strings.section_system }

        GridLayout {
            Layout.fillWidth: true
            columns: root.width >= 940 ? 5 : 3
            columnSpacing: Theme.spacing
            rowSpacing: Theme.spacing

            StatCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                icon: "cpu"
                colorA: "#38BDF8"; colorB: "#2563EB"
                title: App.strings.sys_cpu
                value: Math.round(SystemMonitor.cpuPercent) + "%"
                detail: SystemMonitor.cpuCores + " " + App.strings.sys_cores
                percent: SystemMonitor.cpuPercent
            }
            StatCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                icon: "ram"
                colorA: "#9B5CFF"; colorB: "#6D28D9"
                title: App.strings.sys_ram
                value: Math.round(SystemMonitor.ramPercent) + "%"
                detail: SystemMonitor.ramText
                percent: SystemMonitor.ramPercent
            }
            StatCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                icon: "disk"
                colorA: "#22C55E"; colorB: "#15803D"
                title: App.strings.sys_disk + " (" + SystemMonitor.diskLabel + ")"
                value: Math.round(SystemMonitor.diskPercent) + "%"
                detail: App.strings.sys_free + ": " + SystemMonitor.diskText
                percent: SystemMonitor.diskPercent
                // ড্রাইভ মনিটরের রঙের নিয়ম (ব্যবহারকারী বদলালে এখানেও বদলায়)
                barColor: {
                    var free = 100 - SystemMonitor.diskPercent
                    var band = free >= 50 ? "good" : free >= 20 ? "warn" : free >= 10 ? "low" : "critical"
                    return Drives.bandColors[band] || Theme.usageColor(SystemMonitor.diskPercent)
                }
                onClicked: root.navigateRequested("nav_drive_monitor")
            }
            StatCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                icon: SystemMonitor.batteryPlugged ? "battery-charging" : "battery"
                colorA: "#FACC15"; colorB: "#F59E0B"
                title: App.strings.sys_battery
                value: SystemMonitor.hasBattery ? Math.round(SystemMonitor.batteryPercent) + "%"
                                                : App.strings.battery_none
                detail: !SystemMonitor.hasBattery ? App.strings.battery_none_desc
                        : (!SystemMonitor.batteryPlugged ? App.strings.battery_discharging
                           : (SystemMonitor.batteryPercent >= 99 ? App.strings.battery_full
                                                                 : App.strings.battery_charging))
                percent: SystemMonitor.hasBattery ? SystemMonitor.batteryPercent : -1
                // ব্যাটারিতে বেশি চার্জ = ভালো, তাই উল্টো হিসাব
                barColor: Theme.usageColor(100 - SystemMonitor.batteryPercent)
            }
            StatCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                icon: SystemMonitor.netConnected ? "wifi" : "wifi-off"
                colorA: "#FF4FA3"; colorB: "#DB2777"
                title: App.strings.sys_network
                value: SystemMonitor.netConnected ? App.strings.net_connected : App.strings.net_disconnected
                detail: "↓ " + SystemMonitor.netDownText + "   ↑ " + SystemMonitor.netUpText
            }
        }
    }
}
