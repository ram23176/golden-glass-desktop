// ⚙️ সেটিংস — প্রতিটি পরিবর্তন সঙ্গে সঙ্গে SQLite-এ সংরক্ষিত (অ্যাপ বন্ধ করলেও থাকে)।
// ১. ভাষা  ২. ডিফল্ট থিম  ৩. ওয়ালপেপারের ব্যবধান  ৪. Windows-এর সঙ্গে চালু  ৫. System Tray
// ৬. Desktop Notifications  ৭. অ্যানিমেশন  ৮. পারফরম্যান্স মোড  ৯. ব্যাকআপ  ১০. Restore Default
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Flickable {
    id: root
    contentWidth: width
    contentHeight: column.implicitHeight + 8
    clip: true
    boundsBehavior: Flickable.StopAtBounds
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    onVisibleChanged: if (visible) System.refreshStartup()   // Task Manager থেকে বদলালে ধরতে

    // এক লাইনের সেটিং: আইকন + শিরোনাম/বিবরণ + ডানে নিয়ন্ত্রণ
    component SettingRow: Item {
        id: row
        property string icon: ""
        property string title: ""
        property string desc: ""
        property color colorA: Theme.accent
        property color colorB: Theme.accent2
        default property alias control: slot.data

        Layout.fillWidth: true
        implicitHeight: Math.max(72, textCol.implicitHeight + 24)

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 14
            anchors.rightMargin: 14
            spacing: 14
            IconBadge { icon: row.icon; size: 42; colorA: row.colorA; colorB: row.colorB }
            ColumnLayout {
                id: textCol
                Layout.fillWidth: true
                spacing: 2
                Text { text: row.title; color: Theme.text; font.pixelSize: 15; font.weight: Font.Bold }
                Text {
                    visible: row.desc.length > 0
                    text: row.desc
                    color: Theme.textMuted
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.fillWidth: true
                }
            }
            Item {
                id: slot
                implicitWidth: childrenRect.width
                implicitHeight: childrenRect.height
                Layout.alignment: Qt.AlignVCenter
            }
        }
    }

    component Divider: Rectangle {
        Layout.fillWidth: true
        Layout.leftMargin: 14
        Layout.rightMargin: 14
        Layout.preferredHeight: 1
        color: Theme.divider
    }

    // বিভাগ: শিরোনাম + কার্ড
    component Section: ColumnLayout {
        id: sec
        property string icon: ""
        property string title: ""
        default property alias rows: card.rowsData
        Layout.fillWidth: true
        spacing: 8
        SectionHeader { icon: sec.icon; text: sec.title }
        GlassCard {
            id: card
            property alias rowsData: rowsCol.data
            Layout.fillWidth: true
            Layout.preferredHeight: rowsCol.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 8
            ColumnLayout {
                id: rowsCol
                width: parent.width
                spacing: 0
            }
        }
    }

    ColumnLayout {
        id: column
        width: Math.min(root.width - 4, 900)
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 18

        ColumnLayout {
            spacing: 2
            Text { text: App.strings.settings_title; color: Theme.text; font.pixelSize: 28; font.weight: Font.Bold }
            Text { text: App.strings.settings_subtitle; color: Theme.textMuted; font.pixelSize: 14 }
        }

        // ================= ১. সাধারণ =================
        Section {
            icon: "globe"
            title: App.strings.st_general

            SettingRow {
                icon: "globe"
                title: App.strings.set_language
                desc: App.strings.set_language_desc
                colorA: "#38BDF8"; colorB: "#2563EB"
                Row {
                    spacing: 6
                    ChipButton { text: "বাংলা"; active: App.language === "bn"; onClicked: App.setLanguage("bn") }
                    ChipButton { text: "English"; active: App.language === "en"; onClicked: App.setLanguage("en") }
                }
            }
            Divider {}
            SettingRow {
                icon: "palette"
                title: App.strings.st_default_theme
                desc: App.strings.st_default_theme_desc
                GlassComboBox {
                    width: 230
                    model: Themes.themes.map((t) => ({ text: t.name, value: t.id }))
                    selectedValue: Themes.activeId
                    onPicked: (v) => Themes.applyTheme(v)
                }
            }
            Divider {}
            SettingRow {
                icon: "moon"
                title: App.strings.set_dark
                desc: App.strings.set_dark_desc
                colorA: "#9B5CFF"; colorB: "#6D28D9"
                GlassSwitch { checked: App.darkMode; onToggled: (v) => App.darkMode = v }
            }
        }

        // ================= ২. স্টার্টআপ ও System Tray =================
        Section {
            icon: "monitor"
            title: App.strings.st_startup_section

            SettingRow {
                visible: System.startupSupported
                icon: "activity"
                title: App.strings.st_start_with_windows
                desc: System.startupStatus === "disabled_by_user" ? App.strings.st_startup_blocked
                                                                  : App.strings.st_start_with_windows_desc
                colorA: "#22C55E"; colorB: "#15803D"
                GlassSwitch {
                    checked: System.startupStatus === "on"
                    onToggled: (v) => System.setStartWithWindows(v)
                }
            }
            Divider { visible: System.startupSupported }
            SettingRow {
                icon: "widgets"
                title: App.strings.st_start_minimized
                desc: App.strings.st_start_minimized_desc
                colorA: "#22C55E"; colorB: "#15803D"
                opacity: System.startupStatus === "on" ? 1.0 : 0.55
                GlassSwitch { checked: App.startMinimized; onToggled: (v) => App.startMinimized = v }
            }
            Divider { visible: App.trayAvailable }
            SettingRow {
                visible: App.trayAvailable
                icon: "monitor"
                title: App.strings.set_tray
                desc: App.strings.set_tray_desc
                GlassSwitch { checked: App.minimizeToTray; onToggled: (v) => App.minimizeToTray = v }
            }
            Divider {}
            SettingRow {
                icon: "bell"
                title: App.strings.st_notifications
                desc: App.strings.st_notifications_desc
                colorA: "#FF4FA3"; colorB: "#DB2777"
                GlassSwitch { checked: App.notificationsEnabled; onToggled: (v) => App.notificationsEnabled = v }
            }
            Divider { visible: System.startupSupported }
            SettingRow {
                visible: System.startupSupported
                icon: "settings"
                title: App.strings.st_windows_startup_apps
                desc: App.strings.st_windows_startup_apps_desc
                colorA: "#94A3B8"; colorB: "#475569"
                GlowButton {
                    text: App.strings.st_open
                    primary: false
                    fontSize: 13
                    onClicked: System.openStartupSettings()
                }
            }
        }

        // ================= ৩. ওয়ালপেপার =================
        Section {
            icon: "image"
            title: App.strings.nav_wallpapers

            SettingRow {
                icon: "timer"
                title: App.strings.wp_auto_title
                desc: App.strings.st_wallpaper_auto_desc
                colorA: "#FF4FA3"; colorB: "#C026D3"
                GlassSwitch { checked: Wallpapers.autoEnabled; onToggled: (v) => Wallpapers.setAutoEnabled(v) }
            }
            Divider {}
            SettingRow {
                icon: "clock"
                title: App.strings.wp_interval
                desc: App.strings.st_interval_desc
                colorA: "#FF4FA3"; colorB: "#C026D3"
                GlassComboBox {
                    width: 200
                    model: {
                        var presets = [1, 5, 10, 15, 30, 60]
                        if (presets.indexOf(Wallpapers.intervalMinutes) < 0)
                            presets.push(Wallpapers.intervalMinutes)
                        presets.sort(function (a, b) { return a - b })
                        return presets.map(function (m) {
                            return { value: m, text: (m >= 60 && m % 60 === 0 ? (m / 60) + " " + App.strings.unit_hour
                                                                         : m + " " + App.strings.unit_min) }
                        })
                    }
                    selectedValue: Wallpapers.intervalMinutes
                    onPicked: (v) => Wallpapers.setIntervalMinutes(v)
                }
            }
        }

        // ================= ৪. অ্যানিমেশন ও পারফরম্যান্স =================
        Section {
            icon: "sparkle"
            title: App.strings.st_performance_section

            SettingRow {
                icon: "sparkle"
                title: App.strings.set_animations
                desc: App.strings.set_animations_desc
                colorA: "#FF4FA3"; colorB: "#DB2777"
                GlassSwitch { checked: App.animationsEnabled; onToggled: (v) => App.animationsEnabled = v }
            }
            Divider {}
            SettingRow {
                icon: "activity"
                title: App.strings.set_performance
                desc: App.strings.set_performance_desc
                colorA: "#22C55E"; colorB: "#15803D"
                GlassSwitch { checked: App.performanceMode; onToggled: (v) => App.performanceMode = v }
            }
        }

        // ================= ৫. ব্যাকআপ ও রিসেট =================
        Section {
            icon: "backup"
            title: App.strings.st_data_section

            SettingRow {
                icon: "backup"
                title: App.strings.nav_backup
                desc: App.strings.st_backup_desc
                colorA: "#14B8A6"; colorB: "#0F766E"
                GlowButton {
                    text: App.strings.st_open
                    icon: "backup"
                    primary: false
                    fontSize: 13
                    onClicked: App.navigateRequested("nav_backup")
                }
            }
            Divider {}
            SettingRow {
                icon: "refresh"
                title: App.strings.st_restore_defaults
                desc: App.strings.st_restore_defaults_desc
                colorA: "#FF6B6B"; colorB: "#DC2626"
                GlowButton {
                    text: App.strings.st_restore_defaults
                    icon: "refresh"
                    primary: false
                    fontSize: 13
                    onClicked: defaultsDialog.open()
                }
            }
        }
    }

    ConfirmDialog {
        id: defaultsDialog
        icon: "refresh"
        title: App.strings.st_confirm_defaults_title
        message: App.strings.st_confirm_defaults
        confirmText: App.strings.st_restore_defaults
        onConfirmed: System.restoreDefaults()
    }
}
