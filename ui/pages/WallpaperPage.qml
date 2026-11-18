// 🕉️ Wallpaper Gallery + 🔄 Automatic Wallpaper Changer
// বামে: ক্যাটাগরি ফিল্টার ও ছবির গ্রিড (Drag & Drop দিয়ে যোগ করা যায়)
// ডানে: নির্বাচিত ছবির বিস্তারিত + অটো চেঞ্জার নিয়ন্ত্রণ
import QtCore
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    property int selectedId: -1
    // revision বদলালে (Favorite, মুছে ফেলা, প্রয়োগ) বিস্তারিত নতুন করে পড়া হয়
    readonly property var selected: (Wallpapers.revision >= 0 && selectedId >= 0) ? Wallpapers.details(selectedId) : ({})
    readonly property bool hasSelection: selected.id !== undefined
    // নতুন ছবি কোথায় যাবে: নির্দিষ্ট ক্যাটাগরি খোলা থাকলে সেখানে, নইলে "নিজের ছবি"
    readonly property string importTarget: (Wallpapers.filterCategory !== "all" && Wallpapers.filterCategory !== "favorites")
                                           ? Wallpapers.filterCategory : "my_photos"
    readonly property var intervalPresets: [1, 5, 10, 15, 30, 60]
    readonly property var primaryMonitor: Wallpapers.monitors.length > 0 ? Wallpapers.monitors[0] : null

    function catName(key) { return App.strings["cat_" + key] || key }

    function formatSize(bytes) {
        if (bytes >= 1048576) return (bytes / 1048576).toFixed(1) + " MB"
        return Math.max(1, Math.round(bytes / 1024)) + " KB"
    }

    function pad2(n) { return n < 10 ? "0" + n : "" + n }

    function formatCountdown(ms) {
        var s = Math.max(0, Math.round(ms / 1000))
        var h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60
        return h > 0 ? h + ":" + pad2(m) + ":" + pad2(sec) : pad2(m) + ":" + pad2(sec)
    }

    function intervalLabel(min) {
        return min >= 60 && min % 60 === 0 ? (min / 60) + " " + App.strings.unit_hour
                                           : min + " " + App.strings.unit_min
    }

    function askRemove(id, source) {
        confirmDialog.targetId = id
        confirmDialog.bundled = (source === "bundled")
        confirmDialog.open()
    }

    // লাইভ কাউন্টডাউন
    property real nowMs: Date.now()
    Timer {
        interval: 1000
        repeat: true
        running: root.visible && Wallpapers.autoEnabled && !Wallpapers.paused
        onTriggered: root.nowMs = Date.now()
    }

    onVisibleChanged: {
        if (visible) {
            nowMs = Date.now()
            Wallpapers.refreshMonitors()
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // ================= শিরোনাম, সার্চ, যোগ করুন =================
        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                spacing: 0
                Text { text: App.strings.nav_wallpapers; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text { text: App.strings.wp_count.arg(Wallpapers.totalCount); color: Theme.textMuted; font.pixelSize: 13 }
            }
            Item { Layout.fillWidth: true }

            GlowButton {
                visible: Wallpapers.hiddenCount > 0
                text: App.strings.wp_restore_hidden.arg(Wallpapers.hiddenCount)
                icon: "refresh"
                primary: false
                onClicked: Wallpapers.restoreHidden()
            }

            TextField {
                id: search
                Layout.preferredWidth: 250
                Layout.preferredHeight: 42
                placeholderText: App.strings.wp_search
                placeholderTextColor: Theme.textMuted
                color: Theme.text
                font.pixelSize: 14
                leftPadding: 42
                selectByMouse: true
                selectionColor: Theme.orange
                background: Rectangle {
                    radius: 21
                    color: Theme.glassInput
                    border.width: 1
                    border.color: search.activeFocus ? Theme.borderHover : Theme.border
                }
                SvgIcon { anchors.verticalCenter: parent.verticalCenter; x: 15; name: "search"; size: 17; color: Theme.textMuted }
                onTextChanged: searchDelay.restart()
                Timer { id: searchDelay; interval: 250; onTriggered: Wallpapers.setSearch(search.text) }
            }

            GlowButton {
                text: App.strings.wp_import
                icon: "upload"
                onClicked: {
                    importPopup.choice = root.importTarget
                    importPopup.open()
                }
            }
        }

        // ================= ক্যাটাগরি চিপ =================
        Flow {
            Layout.fillWidth: true
            spacing: 8

            ChipButton {
                text: App.strings.wp_all + "  " + Wallpapers.totalCount
                icon: "grid"
                active: Wallpapers.filterCategory === "all"
                onClicked: Wallpapers.setFilter("all")
            }
            ChipButton {
                text: App.strings.wp_favorites + "  " + Wallpapers.favoritesCount
                icon: "star-filled"
                active: Wallpapers.filterCategory === "favorites"
                dimmed: Wallpapers.favoritesCount === 0
                onClicked: Wallpapers.setFilter("favorites")
            }
            Repeater {
                model: Wallpapers.categories
                delegate: ChipButton {
                    required property var modelData
                    text: root.catName(modelData.key) + "  " + modelData.count
                    active: Wallpapers.filterCategory === modelData.key
                    dimmed: modelData.count === 0
                    onClicked: Wallpapers.setFilter(modelData.key)
                }
            }
        }

        // ================= গ্রিড + ডান প্যানেল =================
        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            GlassCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                padding: 10
                glowIdle: 0.18

                GridView {
                    id: grid
                    anchors.fill: parent
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    readonly property int columns: Math.max(1, Math.floor(width / 205))
                    cellWidth: Math.floor(width / columns)
                    cellHeight: Math.round(cellWidth * 0.66)
                    model: Wallpapers.model
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    delegate: Item {
                        id: cell
                        required property int wallpaperId
                        required property string title
                        required property string thumbUrl
                        required property string resolution
                        required property bool favorite
                        required property bool isCurrent
                        width: grid.cellWidth
                        height: grid.cellHeight

                        WallpaperTile {
                            anchors.fill: parent
                            anchors.margins: 6
                            title: cell.title
                            thumbUrl: cell.thumbUrl
                            resolution: cell.resolution
                            favorite: cell.favorite
                            isCurrent: cell.isCurrent
                            selected: cell.wallpaperId === root.selectedId
                            onClicked: root.selectedId = cell.wallpaperId
                            onDoubleClicked: lightbox.openFor(cell.wallpaperId)
                            onFavoriteClicked: Wallpapers.toggleFavorite(cell.wallpaperId)
                        }
                    }
                }

                // খালি অবস্থা
                ColumnLayout {
                    anchors.centerIn: parent
                    width: Math.min(parent.width - 40, 440)
                    visible: grid.count === 0 && !Wallpapers.importing
                    spacing: 12
                    IconBadge {
                        Layout.alignment: Qt.AlignHCenter
                        icon: "image"
                        size: 72
                        colorA: "#FF4FA3"
                        colorB: "#C026D3"
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        text: Wallpapers.totalCount === 0 ? App.strings.wp_empty_title : App.strings.wp_empty_filtered
                        color: Theme.text
                        font.pixelSize: 18
                        font.weight: Font.Bold
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignHCenter
                        visible: Wallpapers.totalCount === 0
                        text: App.strings.wp_empty_desc
                        color: Theme.textMuted
                        font.pixelSize: 13
                        wrapMode: Text.WordWrap
                    }
                    GlowButton {
                        Layout.alignment: Qt.AlignHCenter
                        text: App.strings.wp_import
                        icon: "upload"
                        onClicked: {
                            importPopup.choice = root.importTarget
                            importPopup.open()
                        }
                    }
                }

                // Drag & Drop
                DropArea {
                    id: drop
                    anchors.fill: parent
                    onEntered: (drag) => {
                        if (drag.hasUrls) drag.accept(Qt.CopyAction)
                        else drag.accepted = false
                    }
                    onDropped: (dropEvent) => {
                        if (dropEvent.hasUrls) {
                            Wallpapers.importFiles(dropEvent.urls, root.importTarget)
                            dropEvent.accept(Qt.CopyAction)
                        }
                    }
                }
                Rectangle {
                    anchors.fill: parent
                    visible: drop.containsDrag
                    radius: Theme.radius
                    color: Theme.accentSoft
                    border.width: 2
                    border.color: Theme.gold
                    Text {
                        anchors.centerIn: parent
                        width: parent.width - 40
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.WordWrap
                        text: App.strings.wp_drop_here.arg(root.catName(root.importTarget))
                        color: Theme.text
                        font.pixelSize: 16
                        font.weight: Font.Bold
                    }
                }

                // ইমপোর্ট চলাকালীন
                Rectangle {
                    anchors.fill: parent
                    visible: Wallpapers.importing
                    radius: Theme.radius
                    color: Theme.dark ? Qt.rgba(0.08, 0.06, 0.12, 0.75) : Qt.rgba(1, 1, 1, 0.75)
                    ColumnLayout {
                        anchors.centerIn: parent
                        width: 300
                        spacing: 10
                        BusyIndicator { Layout.alignment: Qt.AlignHCenter; running: Wallpapers.importing }
                        Text {
                            Layout.alignment: Qt.AlignHCenter
                            text: App.strings.import_progress.arg(Wallpapers.importDone).arg(Wallpapers.importTotal)
                            color: Theme.text
                            font.pixelSize: 14
                        }
                        GlassProgressBar {
                            Layout.fillWidth: true
                            value: Wallpapers.importTotal > 0 ? 100 * Wallpapers.importDone / Wallpapers.importTotal : 0
                        }
                    }
                }
            }

            // ---------------- ডান প্যানেল ----------------
            Flickable {
                objectName: "rightPanel"
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: rightCol.implicitHeight
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                ColumnLayout {
                    id: rightCol
                    width: parent.width - 6
                    spacing: 14

                    // ===== নির্বাচিত ছবির বিস্তারিত =====
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: detailCol.implicitHeight + padding * 2
                        padding: 14

                        ColumnLayout {
                            id: detailCol
                            width: parent.width
                            spacing: 10

                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: Math.round(width * 9 / 16)
                                Rectangle {
                                    anchors.fill: parent
                                    radius: 14
                                    color: Theme.glassInput
                                    border.width: 1
                                    border.color: Theme.borderHover
                                }
                                RoundedImage {
                                    id: bigPreview
                                    anchors.fill: parent
                                    anchors.margins: 3
                                    radius: 12
                                    // কিছু নির্বাচন না করলে বর্তমান Windows ওয়ালপেপার দেখায়
                                    source: root.hasSelection ? root.selected.fileUrl : App.wallpaperSource
                                    sourceSize.width: 720
                                    cache: false
                                }
                                BusyIndicator {
                                    anchors.centerIn: parent
                                    running: bigPreview.status === Image.Loading
                                    visible: running
                                }
                                Rectangle {
                                    visible: !root.hasSelection
                                    anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 10 }
                                    width: curLabel.implicitWidth + 22
                                    height: 26
                                    radius: 13
                                    color: Qt.rgba(0.08, 0.06, 0.12, 0.72)
                                    Text {
                                        id: curLabel
                                        anchors.centerIn: parent
                                        text: App.strings.current_wallpaper
                                        color: "#FFF7E8"
                                        font.pixelSize: 11
                                        font.weight: Font.DemiBold
                                    }
                                }
                                HeaderIconButton {
                                    visible: root.hasSelection
                                    anchors { top: parent.top; right: parent.right; margins: 8 }
                                    size: 34
                                    icon: "expand"
                                    tip: App.strings.wp_preview
                                    onClicked: lightbox.openFor(root.selectedId)
                                }
                            }

                            Text {
                                Layout.fillWidth: true
                                visible: !root.hasSelection
                                text: App.strings.wp_select_hint
                                color: Theme.textMuted
                                font.pixelSize: 13
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.WordWrap
                            }

                            // ---- বিস্তারিত ----
                            ColumnLayout {
                                Layout.fillWidth: true
                                visible: root.hasSelection
                                spacing: 6

                                Text {
                                    Layout.fillWidth: true
                                    text: root.selected.title || ""
                                    color: Theme.text
                                    font.pixelSize: 15
                                    font.weight: Font.Bold
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 2
                                    elide: Text.ElideRight
                                }

                                GridLayout {
                                    Layout.fillWidth: true
                                    columns: 2
                                    columnSpacing: 10
                                    rowSpacing: 4
                                    Text { text: App.strings.wp_resolution; color: Theme.textMuted; font.pixelSize: 12 }
                                    Text {
                                        Layout.fillWidth: true
                                        text: root.hasSelection
                                              ? root.selected.width + " × " + root.selected.height + "  ·  " + App.strings["res_" + root.selected.resolution]
                                              : ""
                                        color: Theme.text
                                        font.pixelSize: 12
                                        font.weight: Font.DemiBold
                                    }
                                    Text { text: App.strings.wp_category; color: Theme.textMuted; font.pixelSize: 12 }
                                    Text { text: root.hasSelection ? root.catName(root.selected.category) : ""; color: Theme.text; font.pixelSize: 12 }
                                    Text { text: App.strings.wp_file_size; color: Theme.textMuted; font.pixelSize: 12 }
                                    Text { text: root.hasSelection ? root.formatSize(root.selected.file_size) : ""; color: Theme.text; font.pixelSize: 12 }
                                    Text { text: App.strings.wp_source; color: Theme.textMuted; font.pixelSize: 12 }
                                    Text {
                                        text: root.selected.source === "user" ? App.strings.wp_source_user : App.strings.wp_source_bundled
                                        color: Theme.text
                                        font.pixelSize: 12
                                    }
                                }

                                // স্ক্রিনের চেয়ে ছোট ছবি হলে সতর্কতা
                                Text {
                                    Layout.fillWidth: true
                                    visible: root.hasSelection && root.primaryMonitor !== null
                                             && (root.selected.width < root.primaryMonitor.width
                                                 || root.selected.height < root.primaryMonitor.height)
                                    text: root.primaryMonitor
                                          ? App.strings.wp_screen_note.arg(root.primaryMonitor.width + "×" + root.primaryMonitor.height)
                                          : ""
                                    color: Theme.accentText
                                    font.pixelSize: 11
                                    wrapMode: Text.WordWrap
                                }

                                GlassComboBox {
                                    id: monitorPick
                                    Layout.fillWidth: true
                                    visible: Wallpapers.monitors.length > 1
                                    model: {
                                        var m = [{ text: App.strings.wp_all_monitors, value: -1 }]
                                        for (var i = 0; i < Wallpapers.monitors.length; i++) {
                                            var mon = Wallpapers.monitors[i]
                                            m.push({ text: App.strings.wp_monitor_n.arg(i + 1) + "  (" + mon.width + "×" + mon.height + ")", value: i })
                                        }
                                        return m
                                    }
                                    property int chosen: -1
                                    selectedValue: chosen
                                    onPicked: (v) => chosen = v
                                }

                                GlowButton {
                                    Layout.fillWidth: true
                                    Layout.topMargin: 4
                                    text: root.selected.isCurrent ? "✓ " + App.strings.wp_current_badge : App.strings.wp_apply
                                    icon: "monitor"
                                    onClicked: Wallpapers.applyWallpaper(root.selectedId, monitorPick.visible ? monitorPick.chosen : -1)
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 8
                                    GlowButton {
                                        Layout.fillWidth: true
                                        primary: false
                                        fontSize: 13
                                        icon: root.selected.favorite ? "star-filled" : "star"
                                        text: root.selected.favorite ? App.strings.wp_fav_remove : App.strings.wp_fav_add
                                        onClicked: Wallpapers.toggleFavorite(root.selectedId)
                                    }
                                    GlowButton {
                                        primary: false
                                        fontSize: 13
                                        icon: "trash"
                                        text: root.selected.source === "bundled" ? App.strings.wp_hide : App.strings.wp_delete
                                        onClicked: root.askRemove(root.selectedId, root.selected.source)
                                    }
                                }
                            }
                        }
                    }

                    // ===== Auto Wallpaper Changer =====
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: autoCol.implicitHeight + padding * 2
                        padding: 16
                        glowIdle: Wallpapers.autoEnabled ? 0.55 : 0.25

                        ColumnLayout {
                            id: autoCol
                            width: parent.width
                            spacing: 12

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 12
                                IconBadge { icon: "timer"; size: 38; colorA: "#FF4FA3"; colorB: "#C026D3" }
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text { text: App.strings.wp_auto_title; color: Theme.text; font.pixelSize: 15; font.weight: Font.Bold }
                                    Text {
                                        text: !Wallpapers.autoEnabled ? App.strings.wp_auto_off
                                              : Wallpapers.paused ? App.strings.wp_auto_paused
                                              : App.strings.wp_auto_next_in.arg(root.formatCountdown(Wallpapers.nextChangeAt - root.nowMs))
                                        color: Wallpapers.autoEnabled && !Wallpapers.paused ? Theme.accentText : Theme.textMuted
                                        font.pixelSize: 12
                                        font.weight: Font.DemiBold
                                    }
                                }
                                GlassSwitch {
                                    checked: Wallpapers.autoEnabled
                                    onToggled: (v) => { root.nowMs = Date.now(); Wallpapers.setAutoEnabled(v) }
                                }
                            }

                            Text {
                                text: App.strings.wp_pool_info.arg(Wallpapers.poolSize)
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }

                            // Previous · Pause/Resume · Next · Random
                            RowLayout {
                                Layout.alignment: Qt.AlignHCenter
                                spacing: 12
                                HeaderIconButton { size: 40; icon: "skip-prev"; tip: App.strings.wp_tip_prev; onClicked: Wallpapers.previous() }
                                HeaderIconButton {
                                    size: 48
                                    highlighted: true
                                    opacity: Wallpapers.autoEnabled ? 1.0 : 0.45
                                    icon: Wallpapers.paused || !Wallpapers.autoEnabled ? "play" : "pause"
                                    tip: Wallpapers.paused ? App.strings.wp_tip_resume : App.strings.wp_tip_pause
                                    onClicked: {
                                        root.nowMs = Date.now()
                                        if (!Wallpapers.autoEnabled) Wallpapers.setAutoEnabled(true)
                                        else Wallpapers.togglePause()
                                    }
                                }
                                HeaderIconButton { size: 40; icon: "skip-next"; tip: App.strings.wp_tip_next; onClicked: { root.nowMs = Date.now(); Wallpapers.next() } }
                                HeaderIconButton { size: 40; icon: "shuffle"; tip: App.strings.wp_tip_random; onClicked: { root.nowMs = Date.now(); Wallpapers.randomNow() } }
                            }

                            Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

                            // সময়ের ব্যবধান
                            Text { text: App.strings.wp_interval; color: Theme.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                            Flow {
                                id: intervalFlow
                                Layout.fillWidth: true
                                spacing: 6
                                property bool customOpen: root.intervalPresets.indexOf(Wallpapers.intervalMinutes) < 0
                                Repeater {
                                    model: root.intervalPresets
                                    delegate: ChipButton {
                                        required property int modelData
                                        fontSize: 12
                                        implicitHeight: 30
                                        text: root.intervalLabel(modelData)
                                        active: Wallpapers.intervalMinutes === modelData
                                        onClicked: {
                                            intervalFlow.customOpen = false
                                            root.nowMs = Date.now()
                                            Wallpapers.setIntervalMinutes(modelData)
                                        }
                                    }
                                }
                                ChipButton {
                                    fontSize: 12
                                    implicitHeight: 30
                                    text: root.intervalPresets.indexOf(Wallpapers.intervalMinutes) < 0
                                          ? App.strings.wp_custom + ": " + root.intervalLabel(Wallpapers.intervalMinutes)
                                          : App.strings.wp_custom
                                    active: intervalFlow.customOpen
                                    onClicked: intervalFlow.customOpen = true
                                }
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                visible: intervalFlow.customOpen
                                spacing: 8
                                TextField {
                                    id: customMinutes
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 36
                                    placeholderText: App.strings.wp_custom_placeholder
                                    placeholderTextColor: Theme.textMuted
                                    color: Theme.text
                                    font.pixelSize: 13
                                    leftPadding: 12
                                    inputMethodHints: Qt.ImhDigitsOnly
                                    validator: IntValidator { bottom: 1; top: 1440 }
                                    background: Rectangle {
                                        radius: 10
                                        color: Theme.glassInput
                                        border.width: 1
                                        border.color: customMinutes.activeFocus ? Theme.borderHover : Theme.border
                                    }
                                    onAccepted: setCustom.clicked()
                                }
                                GlowButton {
                                    id: setCustom
                                    text: App.strings.wp_custom_set
                                    implicitHeight: 36
                                    fontSize: 13
                                    onClicked: {
                                        if (customMinutes.acceptableInput) {
                                            root.nowMs = Date.now()
                                            Wallpapers.setIntervalMinutes(parseInt(customMinutes.text))
                                            customMinutes.text = ""
                                        }
                                    }
                                }
                            }

                            // ক্রম
                            Text { text: App.strings.wp_order; color: Theme.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                            Row {
                                spacing: 6
                                ChipButton {
                                    icon: "list"
                                    text: App.strings.wp_sequential
                                    active: Wallpapers.order === "sequential"
                                    onClicked: Wallpapers.setOrder("sequential")
                                }
                                ChipButton {
                                    icon: "shuffle"
                                    text: App.strings.wp_random
                                    active: Wallpapers.order === "random"
                                    onClicked: Wallpapers.setOrder("random")
                                }
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                SvgIcon { name: "star-filled"; size: 16; color: Theme.accentText }
                                Text {
                                    Layout.fillWidth: true
                                    text: App.strings.wp_fav_only
                                    color: Theme.text
                                    font.pixelSize: 13
                                }
                                GlassSwitch {
                                    checked: Wallpapers.favoritesOnly
                                    onToggled: (v) => Wallpapers.setFavoritesOnly(v)
                                }
                            }

                            Text { text: App.strings.wp_rotation_source; color: Theme.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                            GlassComboBox {
                                Layout.fillWidth: true
                                model: {
                                    var m = [{ text: App.strings.wp_all_categories + "  (" + Wallpapers.totalCount + ")", value: "all" }]
                                    var cats = Wallpapers.categories
                                    for (var i = 0; i < cats.length; i++)
                                        m.push({ text: root.catName(cats[i].key) + "  (" + cats[i].count + ")", value: cats[i].key })
                                    return m
                                }
                                selectedValue: Wallpapers.rotationCategory
                                onPicked: (v) => Wallpapers.setRotationCategory(v)
                            }

                            Text { text: App.strings.wp_fit; color: Theme.textMuted; font.pixelSize: 12; font.weight: Font.DemiBold }
                            GlassComboBox {
                                Layout.fillWidth: true
                                model: ["fill", "fit", "stretch", "center", "span", "tile"].map(
                                           (k) => ({ text: App.strings["fit_" + k], value: k }))
                                selectedValue: Wallpapers.fitMode
                                onPicked: (v) => Wallpapers.setFitMode(v)
                            }

                            // একাধিক মনিটর থাকলেই দেখায়
                            Text {
                                visible: Wallpapers.monitors.length > 1
                                text: App.strings.wp_multi + " (" + Wallpapers.monitors.length + ")"
                                color: Theme.textMuted
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            Flow {
                                Layout.fillWidth: true
                                visible: Wallpapers.monitors.length > 1
                                spacing: 6
                                ChipButton {
                                    text: App.strings.wp_multi_same
                                    active: Wallpapers.multiMonitorMode === "same"
                                    onClicked: Wallpapers.setMultiMonitorMode("same")
                                }
                                ChipButton {
                                    text: App.strings.wp_multi_diff
                                    active: Wallpapers.multiMonitorMode === "different"
                                    onClicked: Wallpapers.setMultiMonitorMode("different")
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // ================= ইমপোর্ট: ক্যাটাগরি নির্বাচন =================
    Popup {
        id: importPopup
        objectName: "importPopup"
        property string choice: "my_photos"
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(600, parent ? parent.width - 80 : 600)
        padding: 0
        modal: true
        focus: true
        Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, 0.55) }
        background: Item {}
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.animNormal } }

        contentItem: GlassCard {
            implicitHeight: importCol.implicitHeight + padding * 2
            radius: Theme.radiusLarge
            padding: 24
            fillColor: Theme.popupFill
            glowIdle: 0.6

            ColumnLayout {
                id: importCol
                width: parent.width
                spacing: 14
                RowLayout {
                    spacing: 12
                    IconBadge { icon: "upload"; size: 40 }
                    Text { text: App.strings.import_title; color: Theme.text; font.pixelSize: 18; font.weight: Font.Bold }
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: Wallpapers.categories
                        delegate: ChipButton {
                            required property var modelData
                            text: root.catName(modelData.key)
                            active: importPopup.choice === modelData.key
                            onClicked: importPopup.choice = modelData.key
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    SvgIcon { Layout.alignment: Qt.AlignTop; name: "shield"; size: 18; color: Theme.accentText }
                    Text {
                        Layout.fillWidth: true
                        text: App.strings.import_license_note
                        color: Theme.textMuted
                        font.pixelSize: 12
                        wrapMode: Text.WordWrap
                    }
                }
                RowLayout {
                    spacing: 10
                    Item { Layout.fillWidth: true }
                    GlowButton { text: App.strings.btn_cancel; primary: false; onClicked: importPopup.close() }
                    GlowButton {
                        text: App.strings.import_choose_files
                        icon: "image"
                        onClicked: {
                            importPopup.close()
                            fileDialog.open()
                        }
                    }
                }
            }
        }
    }

    FileDialog {
        id: fileDialog
        title: App.strings.file_dialog_title
        fileMode: FileDialog.OpenFiles
        currentFolder: StandardPaths.writableLocation(StandardPaths.PicturesLocation)
        nameFilters: [App.strings.file_filter_images + " (*.jpg *.jpeg *.png *.bmp *.webp *.jfif *.tif *.tiff)"]
        onAccepted: Wallpapers.importFiles(selectedFiles, importPopup.choice)
    }

    // ================= মুছে ফেলা / লুকানো নিশ্চিতকরণ =================
    ConfirmDialog {
        id: confirmDialog
        objectName: "confirmDialog"
        property int targetId: -1
        property bool bundled: false
        title: bundled ? App.strings.confirm_hide_title : App.strings.confirm_delete_title
        message: bundled ? App.strings.confirm_hide_bundled : App.strings.confirm_delete_user
        confirmText: bundled ? App.strings.wp_hide : App.strings.wp_delete
        onConfirmed: {
            if (root.selectedId === targetId) root.selectedId = -1
            Wallpapers.removeWallpaper(targetId)
        }
    }

    // ================= পূর্ণ আকারে প্রিভিউ (Lightbox) =================
    Popup {
        id: lightbox
        objectName: "lightbox"
        property int wid: -1
        readonly property var info: (Wallpapers.revision >= 0 && wid >= 0) ? Wallpapers.details(wid) : ({})

        function openFor(id) {
            wid = id
            root.selectedId = id
            open()
            forceActiveFocus()
        }
        function step(delta) {
            var row = Wallpapers.model.indexOf(wid) + delta
            var count = Wallpapers.model.count
            if (count === 0) return
            row = (row + count) % count
            wid = Wallpapers.model.idAt(row)
            root.selectedId = wid
        }

        parent: Overlay.overlay
        x: 0
        y: 0
        width: parent ? parent.width : 800
        height: parent ? parent.height : 600
        padding: 0
        modal: true
        focus: true
        closePolicy: Popup.CloseOnEscape
        background: Rectangle { color: Qt.rgba(0.03, 0.02, 0.05, 0.94) }
        enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.animNormal } }
        exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.animFast } }

        contentItem: FocusScope {
            focus: true
            Keys.onLeftPressed: lightbox.step(-1)
            Keys.onRightPressed: lightbox.step(1)
            Keys.onReturnPressed: Wallpapers.applyWallpaper(lightbox.wid, -1)

            Image {
                id: fullImage
                anchors.fill: parent
                anchors.margins: 70
                anchors.topMargin: 84
                source: lightbox.visible && lightbox.info.fileUrl ? lightbox.info.fileUrl : ""
                sourceSize.width: 2560
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                smooth: true
                mipmap: true
            }
            BusyIndicator { anchors.centerIn: parent; running: fullImage.status === Image.Loading }
            TapHandler { onTapped: lightbox.close() }

            // উপরের বার
            RowLayout {
                anchors { top: parent.top; left: parent.left; right: parent.right; margins: 18 }
                spacing: 12
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2
                    Text {
                        Layout.fillWidth: true
                        text: lightbox.info.title || ""
                        color: "#FFF7E8"
                        font.pixelSize: 18
                        font.weight: Font.Bold
                        elide: Text.ElideRight
                    }
                    Text {
                        text: lightbox.info.id !== undefined
                              ? lightbox.info.width + " × " + lightbox.info.height + "  ·  "
                                + App.strings["res_" + lightbox.info.resolution] + "  ·  " + root.catName(lightbox.info.category)
                              : ""
                        color: "#CDBBA5"
                        font.pixelSize: 13
                    }
                }
                GlowButton {
                    text: App.strings.wp_apply
                    icon: "monitor"
                    onClicked: Wallpapers.applyWallpaper(lightbox.wid, -1)
                }
                HeaderIconButton { icon: "close"; tip: App.strings.btn_close; onClicked: lightbox.close() }
            }

            HeaderIconButton {
                anchors { left: parent.left; verticalCenter: parent.verticalCenter; leftMargin: 14 }
                visible: Wallpapers.model.count > 1
                size: 46
                icon: "chevron-left"
                onClicked: lightbox.step(-1)
            }
            HeaderIconButton {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter; rightMargin: 14 }
                visible: Wallpapers.model.count > 1
                size: 46
                icon: "chevron-right"
                onClicked: lightbox.step(1)
            }
        }
    }
}
