// উপরের Header: সার্চ, ভাষা, নোটিফিকেশন, ডার্ক মোড ও উইন্ডো বাটন।
// ফাঁকা জায়গা ধরে টানলে উইন্ডো সরে, ডাবল-ক্লিক করলে Maximize/Restore।
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"

GlassCard {
    id: root
    property bool maximized: false
    signal searchSubmitted(string query)
    signal notificationsClicked()
    signal dragRequested()
    signal minimizeClicked()
    signal maximizeClicked()
    signal closeClicked()

    radius: Theme.radiusLarge
    padding: 10
    glowIdle: 0.18

    // ড্র্যাগ ও ডাবল-ক্লিক (বাটনগুলোর নিচের স্তরে)
    Item {
        anchors.fill: parent
        DragHandler {
            target: null
            onActiveChanged: if (active) root.dragRequested()
        }
        TapHandler {
            onDoubleTapped: root.maximizeClicked()
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 4
        spacing: 10

        // ---- সার্চ বক্স ----
        TextField {
            id: search
            Layout.preferredWidth: 380
            Layout.preferredHeight: 42
            placeholderText: App.strings.search_placeholder
            placeholderTextColor: Theme.textMuted
            color: Theme.text
            font.pixelSize: 14
            leftPadding: 44
            selectByMouse: true
            selectionColor: Theme.orange
            background: Rectangle {
                radius: 21
                color: Theme.glassInput
                border.width: 1
                border.color: search.activeFocus ? Theme.borderHover : Theme.border
            }
            SvgIcon {
                anchors.verticalCenter: parent.verticalCenter
                x: 16
                name: "search"
                size: 18
                color: Theme.textMuted
            }
            onAccepted: {
                root.searchSubmitted(text)
                text = ""
                focus = false
            }
        }

        Item { Layout.fillWidth: true }   // ফাঁকা জায়গা (ড্র্যাগ করা যায়)

        HeaderIconButton {
            label: App.strings.lang_toggle_label
            tip: App.strings.tip_language
            onClicked: App.toggleLanguage()
        }
        HeaderIconButton {
            icon: "bell"
            tip: App.strings.tip_notifications
            onClicked: root.notificationsClicked()
        }
        HeaderIconButton {
            icon: App.darkMode ? "moon" : "sun"
            tip: App.strings.tip_dark_mode
            onClicked: App.darkMode = !App.darkMode
        }

        Rectangle {
            Layout.preferredWidth: 1
            Layout.preferredHeight: 28
            Layout.leftMargin: 4
            Layout.rightMargin: 4
            color: Theme.divider
        }

        WindowButton { icon: "minimize"; tip: App.strings.tip_minimize; onClicked: root.minimizeClicked() }
        WindowButton {
            icon: root.maximized ? "restore" : "maximize"
            tip: root.maximized ? App.strings.tip_restore : App.strings.tip_maximize
            onClicked: root.maximizeClicked()
        }
        WindowButton { icon: "close"; tip: App.strings.tip_close; danger: true; onClicked: root.closeClicked() }
    }
}
