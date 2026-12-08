// Golden Glass Desktop — মূল উইন্ডো।
// গঠন:  [Sidebar] [Header + পেজ (StackLayout)]
// Python থেকে পাওয়া অবজেক্ট: App (AppController), SystemMonitor
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"
import "../pages"

Window {
    id: win

    width: Math.min(1320, Screen.desktopAvailableWidth - 40)
    height: Math.min(820, Screen.desktopAvailableHeight - 40)
    minimumWidth: 1040
    minimumHeight: 680
    visible: false          // main.py দেখায় (Windows-এর সঙ্গে চালু হলে Tray-তে থাকে)
    title: App.appName
    color: Theme.background
    flags: Qt.Window | Qt.FramelessWindowHint

    readonly property bool maximized: visibility === Window.Maximized || visibility === Window.FullScreen
    property int currentIndex: 0

    // Sidebar-এর মেনু — StackLayout-এর পেজগুলো ঠিক এই ক্রমেই সাজানো
    readonly property var navItems: [
        { key: "nav_dashboard",     icon: "home" },
        { key: "nav_themes",        icon: "palette" },
        { key: "nav_wallpapers",    icon: "image" },
        { key: "nav_folder_color",  icon: "folder" },
        { key: "nav_drive_monitor", icon: "drive" },
        { key: "nav_cleaner",       icon: "broom" },
        { key: "nav_widgets",       icon: "widgets" },
        { key: "nav_appearance",    icon: "sparkle" },
        { key: "nav_settings",      icon: "settings" },
        { key: "nav_backup",        icon: "backup" },
        { key: "nav_about",         icon: "info" }
    ]

    function navigate(key) {
        for (var i = 0; i < navItems.length; i++) {
            if (navItems[i].key === key) {
                currentIndex = i
                return true
            }
        }
        return false
    }

    // Header-এর সার্চ: মেনুর নামের সঙ্গে মিলিয়ে সেই পেজে নিয়ে যায়
    function search(query) {
        var q = query.trim().toLowerCase()
        if (q.length === 0)
            return
        for (var i = 0; i < navItems.length; i++) {
            var label = String(App.strings[navItems[i].key]).toLowerCase()
            if (label.indexOf(q) >= 0 || navItems[i].key.indexOf(q) >= 0) {
                currentIndex = i
                return
            }
        }
        toast.show(App.strings.search_not_found + ": \"" + query.trim() + "\"")
    }

    function toggleMaximize() {
        if (maximized)
            showNormal()
        else
            showMaximized()
    }

    // App-এর সেটিংস → Theme
    Binding { target: Theme; property: "p"; value: Themes.palette }
    Binding { target: Theme; property: "look"; value: Themes.look }
    Binding { target: Theme; property: "animations"; value: App.animationsEnabled }
    Binding { target: Theme; property: "performance"; value: App.performanceMode }

    // উইন্ডোতে ফিরে এলে ওয়ালপেপার বদলেছে কি না দেখা
    onActiveChanged: if (active) App.refreshWallpaper()
    // Minimize থাকলে সিস্টেম মনিটর থামিয়ে CPU বাঁচানো
    onVisibilityChanged: SystemMonitor.setPaused(win.visibility === Window.Minimized || win.visibility === Window.Hidden)

    Component.onCompleted: {
        x = Screen.virtualX + (Screen.width - width) / 2
        y = Screen.virtualY + (Screen.height - height) / 2
    }

    // ✕ চাপলে: Tray চালু থাকলে লুকিয়ে যায় (অটো ওয়ালপেপার চলতে থাকে), নইলে সম্পূর্ণ বন্ধ
    onClosing: (close) => {
        if (App.minimizeToTray && App.trayAvailable) {
            close.accepted = false
            win.hide()
            App.notifyHiddenToTray()
        } else {
            App.exitApp()
        }
    }

    // Python থেকে আসা বার্তা → Toast  (key + আর্গুমেন্ট → অনুবাদিত লেখা)
    function showNotice(key, args) {
        var text = App.strings[key] || key
        for (var i = 0; i < args.length; i++) {
            if (text.indexOf("%" + (i + 1)) >= 0)
                text = text.arg(args[i])
        }
        toast.show(text)
    }
    Connections {
        target: Wallpapers
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Folders
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Drives
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Themes
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Widgets
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: System
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Backup
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: Cleaner
        function onNotify(key, args) { win.showNotice(key, args) }
    }
    Connections {
        target: App
        function onNavigateRequested(key) { win.navigate(key) }
    }

    AppBackground { anchors.fill: parent }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 14

        Sidebar {
            Layout.preferredWidth: 252
            Layout.fillHeight: true
            items: win.navItems
            currentIndex: win.currentIndex
            onNavigate: (index) => win.currentIndex = index
            onDragRequested: win.startSystemMove()
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            TitleBar {
                Layout.fillWidth: true
                Layout.preferredHeight: 62
                maximized: win.maximized
                onSearchSubmitted: (query) => win.search(query)
                onNotificationsClicked: toast.show(App.strings.notifications_empty)
                onDragRequested: win.startSystemMove()
                onMinimizeClicked: win.showMinimized()
                onMaximizeClicked: win.toggleMaximize()
                onCloseClicked: win.close()
            }

            StackLayout {
                id: stack
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: win.currentIndex
                onCurrentIndexChanged: pageFade.restart()
                // থিম প্রিভিউ বার দেখা গেলে পেজের নিচের অংশ যেন ঢাকা না পড়ে
                Layout.bottomMargin: previewBar.visible ? 74 : 0

                DashboardPage {
                    onNavigateRequested: (key) => win.navigate(key)
                }
                ThemePage { objectName: "themePage" }
                WallpaperPage { objectName: "wallpaperPage" }
                FolderColorPage { objectName: "folderPage" }
                DrivePage { objectName: "drivePage" }
                CleanerPage { objectName: "cleanerPage" }
                WidgetsPage { objectName: "widgetsPage" }
                AppearancePage { objectName: "appearancePage" }
                SettingsPage {}
                BackupPage { objectName: "backupPage" }
                AboutPage {}
            }
        }
    }

    // পেজ বদলানোর সময় হালকা fade-in
    NumberAnimation {
        id: pageFade
        target: stack
        property: "opacity"
        from: 0.0
        to: 1.0
        duration: Theme.animNormal
        easing.type: Easing.OutCubic
    }

    // থিম প্রিভিউ / এডিট চলাকালীন সব পেজের নিচে — অন্য পেজে গিয়েও দেখে নেওয়া যায়
    GlassCard {
        id: previewBar
        objectName: "previewBar"
        visible: Themes.previewId !== "" || Themes.editing
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.horizontalCenterOffset: 133
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 26
        width: barRow.implicitWidth + padding * 2
        height: 60
        radius: 30
        padding: 10
        fillColor: Theme.popupFill
        glowIdle: 0.9
        z: 90

        RowLayout {
            id: barRow
            anchors.centerIn: parent
            spacing: 12
            SvgIcon { Layout.leftMargin: 8; name: Themes.editing ? "palette" : "expand"; size: 18; color: Theme.accentText }
            Text {
                text: Themes.editing ? App.strings.th_editor_title + " — " + (Themes.draft.name || "")
                                     : App.strings.th_previewing.arg(Themes.previewName)
                color: Theme.text
                font.pixelSize: 14
                font.weight: Font.DemiBold
            }
            GlowButton {
                text: Themes.editing ? App.strings.th_save : App.strings.th_apply
                icon: "check"
                fontSize: 13
                implicitHeight: 38
                onClicked: Themes.editing ? Themes.saveDraft() : Themes.applyPreview()
            }
            GlowButton {
                text: App.strings.th_cancel_preview
                primary: false
                fontSize: 13
                implicitHeight: 38
                onClicked: Themes.editing ? Themes.cancelDraft() : Themes.cancelPreview()
            }
        }
    }

    Toast {
        id: toast
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: previewBar.visible ? 100 : 30
        z: 100
    }

    ResizeHandles { window: win }
}
