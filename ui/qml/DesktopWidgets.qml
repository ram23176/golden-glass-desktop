// ডেস্কটপ উইজেটগুলো — মূল উইন্ডো থেকে আলাদা, তাই অ্যাপ Tray-তে থাকলেও দেখা যায়।
// main.py এই ফাইলটি Main.qml-এর পরে লোড করে।
import QtQuick
import "../widgets"

QtObject {
    property Window clockWidget: WidgetWindow {
        id: clockWin
        objectName: "clockWidget"
        widgetId: "clock"
        label: App.strings.wg_clock
        ClockFace {
            anchors.fill: parent
            options: clockWin.cfg.options || ({})
            accent: clockWin.accent
            live: clockWin.visible
        }
    }

    property Window systemWidget: WidgetWindow {
        id: systemWin
        objectName: "systemWidget"
        widgetId: "system"
        label: App.strings.wg_system
        SystemFace {
            anchors.fill: parent
            options: systemWin.cfg.options || ({})
            accent: systemWin.accent
        }
    }

    property Window shortcutsWidget: WidgetWindow {
        id: shortcutsWin
        objectName: "shortcutsWidget"
        widgetId: "shortcuts"
        label: App.strings.wg_shortcuts
        ShortcutsFace {
            anchors.fill: parent
            anchors.topMargin: 14
            accent: shortcutsWin.accent
        }
    }
}
