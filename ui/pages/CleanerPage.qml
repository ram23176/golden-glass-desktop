// 🧹 RAM Cleaner
// বামে: অপ্রয়োজনীয় ফাইল — ক্যাটাগরি স্ক্যান, নির্বাচন, মোছা
// ডানে: RAM ব্যবহার ও এক ক্লিকে পরিষ্কার, নিরাপত্তার তথ্য, পরিসংখ্যান
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    readonly property var locale: Qt.locale(App.language === "bn" ? "bn_IN" : "en_US")
    readonly property bool busy: Cleaner.scanning || Cleaner.cleaning
    readonly property var catStyle: ({
        "temp":          { icon: "clock",   a: "#F59E0B", b: "#B45309" },
        "recycle_bin":   { icon: "trash",   a: "#EF4444", b: "#991B1B" },
        "browser_cache": { icon: "globe",   a: "#38BDF8", b: "#2563EB" },
        "error_reports": { icon: "info",    a: "#9B5CFF", b: "#6D28D9" },
        "shader_cache":  { icon: "monitor", a: "#14B8A6", b: "#0F766E" }
    })

    function formatTime(iso) {
        var d = new Date(iso)
        return isNaN(d.getTime()) ? "" : d.toLocaleString(locale, "d MMM yyyy, hh:mm AP")
    }

    onVisibleChanged: if (visible) Cleaner.ensureScanned()

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        // ================= শিরোনাম =================
        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { text: App.strings.nav_cleaner; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.cl_subtitle
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
            ChipButton { icon: "check"; text: App.strings.cl_total_freed.arg(Cleaner.totalFreedText) }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= অপ্রয়োজনীয় ফাইল =================
            GlassCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                padding: 16

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        SectionHeader { icon: "trash"; text: App.strings.cl_junk_title }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: Cleaner.scanning ? App.strings.cl_scanning
                                                   : (Cleaner.scanned ? App.strings.cl_found.arg(Cleaner.foundSizeText) : "")
                            color: Cleaner.scanning ? Theme.textMuted : Theme.accentText
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                        }
                        ChipButton {
                            icon: "refresh"
                            text: App.strings.cl_scan
                            fontSize: 12
                            implicitHeight: 30
                            dimmed: root.busy
                            onClicked: if (!root.busy) Cleaner.scan()
                        }
                    }

                    Flickable {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        contentWidth: width
                        contentHeight: catCol.implicitHeight
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        ColumnLayout {
                            id: catCol
                            width: parent.width - 8
                            spacing: 8

                            Repeater {
                                model: Cleaner.categories
                                delegate: Rectangle {
                                    id: cat
                                    required property var modelData
                                    readonly property var st: root.catStyle[modelData.key]
                                    Layout.fillWidth: true
                                    implicitHeight: 70
                                    radius: 14
                                    color: catHover.hovered ? Theme.glassHover : Theme.glassInput
                                    border.width: cat.modelData.selected ? 2 : 1
                                    border.color: cat.modelData.selected ? Theme.gold : Theme.border
                                    opacity: Cleaner.cleaning ? 0.6 : 1.0

                                    RowLayout {
                                        anchors.fill: parent
                                        anchors.leftMargin: 14
                                        anchors.rightMargin: 16
                                        spacing: 12

                                        // চেকবক্স
                                        Rectangle {
                                            width: 22
                                            height: 22
                                            radius: 6
                                            color: cat.modelData.selected ? Theme.gold : "transparent"
                                            border.width: 2
                                            border.color: cat.modelData.selected ? Theme.gold : Theme.textMuted
                                            SvgIcon {
                                                anchors.centerIn: parent
                                                visible: cat.modelData.selected
                                                name: "check"
                                                size: 14
                                                color: Theme.onAccent
                                            }
                                        }
                                        IconBadge { icon: cat.st.icon; colorA: cat.st.a; colorB: cat.st.b; size: 40 }
                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            spacing: 2
                                            Text {
                                                Layout.fillWidth: true
                                                text: App.strings["cl_cat_" + cat.modelData.key]
                                                color: Theme.text
                                                font.pixelSize: 14
                                                font.weight: Font.DemiBold
                                                elide: Text.ElideRight
                                            }
                                            Text {
                                                Layout.fillWidth: true
                                                text: App.strings["cl_cat_" + cat.modelData.key + "_desc"]
                                                color: Theme.textMuted
                                                font.pixelSize: 11
                                                elide: Text.ElideRight
                                            }
                                        }
                                        ColumnLayout {
                                            spacing: 0
                                            Text {
                                                Layout.alignment: Qt.AlignRight
                                                text: !cat.modelData.scanned ? "…"
                                                      : (cat.modelData.size > 0 ? cat.modelData.sizeText : App.strings.cl_nothing)
                                                color: cat.modelData.size > 0 ? Theme.accentText : Theme.textMuted
                                                font.pixelSize: 15
                                                font.weight: Font.Bold
                                            }
                                            Text {
                                                Layout.alignment: Qt.AlignRight
                                                visible: cat.modelData.scanned && cat.modelData.files > 0
                                                text: App.strings.cl_files.arg(cat.modelData.files)
                                                color: Theme.textMuted
                                                font.pixelSize: 11
                                            }
                                        }
                                    }
                                    HoverHandler { id: catHover; cursorShape: Qt.PointingHandCursor }
                                    TapHandler {
                                        enabled: !Cleaner.cleaning
                                        onTapped: Cleaner.setSelected(cat.modelData.key, !cat.modelData.selected)
                                    }
                                }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        ColumnLayout {
                            spacing: 0
                            Text {
                                text: App.strings.cl_selected
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }
                            Text {
                                text: Cleaner.scanned ? Cleaner.selectedSizeText : "…"
                                color: Theme.text
                                font.pixelSize: 22
                                font.weight: Font.Bold
                            }
                        }
                        Item { Layout.fillWidth: true }
                        GlowButton {
                            Layout.preferredWidth: 240
                            enabled: !root.busy && Cleaner.selectedSize > 0
                            opacity: enabled ? 1.0 : 0.5
                            icon: "broom"
                            text: Cleaner.cleaning ? App.strings.cl_cleaning : App.strings.cl_clean_button
                            onClicked: confirmClean.open()
                        }
                    }
                }
            }

            // ================= ডান অংশ =================
            Flickable {
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: rightCol.implicitHeight + 4
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                ColumnLayout {
                    id: rightCol
                    width: parent.width - 8
                    spacing: 14

                    // ---------- RAM ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: memCol.implicitHeight + padding * 2
                        padding: 16
                        glowIdle: 0.45

                        ColumnLayout {
                            id: memCol
                            width: parent.width
                            spacing: 12

                            SectionHeader { icon: "ram"; text: App.strings.cl_mem_title }

                            // ব্যবহারের রিং
                            Item {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.preferredWidth: 150
                                Layout.preferredHeight: 150

                                Canvas {
                                    id: ring
                                    anchors.fill: parent
                                    property real value: SystemMonitor.ramPercent
                                    property color barColor: Theme.usageColor(SystemMonitor.ramPercent)
                                    property color trackColor: Theme.track
                                    onValueChanged: requestPaint()
                                    onBarColorChanged: requestPaint()
                                    onTrackColorChanged: requestPaint()
                                    onPaint: {
                                        var ctx = getContext("2d")
                                        var r = width / 2 - 9
                                        ctx.reset()
                                        ctx.lineWidth = 14
                                        ctx.lineCap = "round"
                                        ctx.strokeStyle = trackColor
                                        ctx.beginPath()
                                        ctx.arc(width / 2, height / 2, r, 0, 2 * Math.PI)
                                        ctx.stroke()
                                        ctx.strokeStyle = barColor
                                        ctx.beginPath()
                                        ctx.arc(width / 2, height / 2, r, -Math.PI / 2,
                                                -Math.PI / 2 + 2 * Math.PI * Math.max(0, Math.min(100, value)) / 100)
                                        ctx.stroke()
                                    }
                                }
                                Column {
                                    anchors.centerIn: parent
                                    spacing: 0
                                    Text {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        text: Math.round(SystemMonitor.ramPercent) + "%"
                                        color: Theme.text
                                        font.pixelSize: 32
                                        font.weight: Font.Bold
                                    }
                                    Text {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        text: App.strings.cl_mem_used
                                        color: Theme.textMuted
                                        font.pixelSize: 12
                                    }
                                }
                            }
                            Text {
                                Layout.alignment: Qt.AlignHCenter
                                text: SystemMonitor.ramText
                                color: Theme.text
                                font.pixelSize: 14
                                font.weight: Font.DemiBold
                            }

                            GlowButton {
                                Layout.fillWidth: true
                                enabled: !Cleaner.memBusy
                                opacity: enabled ? 1.0 : 0.6
                                icon: "ram"
                                text: Cleaner.memBusy ? App.strings.cl_mem_busy : App.strings.cl_mem_button
                                onClicked: Cleaner.cleanMemory()
                            }
                            Text {
                                Layout.fillWidth: true
                                visible: Cleaner.memLastText.length > 0
                                horizontalAlignment: Text.AlignHCenter
                                text: App.strings.cl_mem_last.arg(Cleaner.memLastText)
                                color: Theme.green
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.cl_mem_hint
                                color: Theme.textMuted
                                font.pixelSize: 11
                                wrapMode: Text.WordWrap
                                lineHeight: 1.15
                            }
                        }
                    }

                    // ---------- পরিসংখ্যান ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: statCol.implicitHeight + padding * 2
                        padding: 14
                        glow: false
                        ColumnLayout {
                            id: statCol
                            width: parent.width
                            spacing: 6
                            SectionHeader { icon: "clock"; text: App.strings.cl_stats_title }
                            Text {
                                Layout.fillWidth: true
                                text: Cleaner.lastCleanAt.length > 0
                                      ? App.strings.cl_last_clean.arg(root.formatTime(Cleaner.lastCleanAt))
                                      : App.strings.cl_never
                                color: Theme.text
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.cl_total_freed.arg(Cleaner.totalFreedText)
                                color: Theme.textMuted
                                font.pixelSize: 12
                            }
                        }
                    }

                    // ---------- নিরাপত্তা ----------
                    GlassCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: safeCol.implicitHeight + padding * 2
                        padding: 14
                        glow: false
                        ColumnLayout {
                            id: safeCol
                            width: parent.width
                            spacing: 6
                            SectionHeader { icon: "shield"; text: App.strings.cl_safe_title }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.cl_safe_desc
                                color: Theme.textMuted
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                                lineHeight: 1.15
                            }
                        }
                    }
                }
            }
        }
    }

    ConfirmDialog {
        id: confirmClean
        objectName: "confirmClean"
        icon: "broom"
        title: App.strings.cl_confirm_title
        message: App.strings.cl_confirm_msg.arg(Cleaner.selectedSizeText)
        confirmText: App.strings.cl_clean_button
        onConfirmed: Cleaner.clean()
    }
}
