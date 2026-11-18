// 🪟 ডেস্কটপ উইজেট — ঘড়ি, সিস্টেম মনিটর, শর্টকাট: চালু/বন্ধ, প্রিভিউ ও সব সেটিং।
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../themes"
import "../components"
import "../widgets"

Item {
    id: root

    property string colorTarget: ""

    function cfg(id) { return Widgets.config[id] || ({}) }
    function accentOf(id) { var c = cfg(id).color; return (c && c.length) ? c : Theme.accent }

    // ---------- প্রতিটি উইজেটের সাধারণ সেটিং ----------
    component CommonSettings: ColumnLayout {
        id: cs
        property string wid: ""
        readonly property var c: root.cfg(wid)
        Layout.fillWidth: true
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            Text { text: App.strings.wg_opacity; color: Theme.textMuted; font.pixelSize: 12; Layout.preferredWidth: 110 }
            GlassSlider {
                id: opSlider
                Layout.fillWidth: true
                from: 0.2; to: 1.0; stepSize: 0.05
                value: cs.c.opacity !== undefined ? cs.c.opacity : 0.75
                onMoved: Widgets.setValue(cs.wid, "opacity", value)
            }
            Text { text: Math.round(opSlider.value * 100) + "%"; color: Theme.accentText; font.pixelSize: 12; font.weight: Font.Bold; Layout.preferredWidth: 40 }
        }

        Flow {
            Layout.fillWidth: true
            spacing: 8
            ChipButton {
                icon: "pin"; fontSize: 12; implicitHeight: 30
                text: App.strings.wg_on_top
                active: cs.c.alwaysOnTop === true
                onClicked: Widgets.setValue(cs.wid, "alwaysOnTop", !(cs.c.alwaysOnTop === true))
            }
            ChipButton {
                icon: cs.c.locked ? "lock" : "unlock"; fontSize: 12; implicitHeight: 30
                text: App.strings.wg_lock_position
                active: cs.c.locked === true
                onClicked: Widgets.setValue(cs.wid, "locked", !(cs.c.locked === true))
            }
            ChipButton {
                icon: "refresh"; fontSize: 12; implicitHeight: 30
                text: App.strings.wg_reset_position
                onClicked: Widgets.resetPosition(cs.wid)
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Text { text: App.strings.wg_color; color: Theme.textMuted; font.pixelSize: 12; Layout.preferredWidth: 110 }
            Flow {
                Layout.fillWidth: true
                spacing: 6
                ChipButton {
                    text: App.strings.wg_theme_color; fontSize: 11; implicitHeight: 26
                    active: !(cs.c.color && cs.c.color.length)
                    onClicked: Widgets.setValue(cs.wid, "color", "")
                }
                Repeater {
                    model: Folders.palette.slice(0, 8)
                    delegate: Rectangle {
                        id: sw
                        required property var modelData
                        width: 24; height: 24; radius: 12
                        color: modelData.hex
                        border.width: (cs.c.color || "").toUpperCase() === modelData.hex.toUpperCase() ? 3 : 1
                        border.color: border.width > 1 ? Theme.text : Qt.rgba(1, 1, 1, 0.4)
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                        TapHandler { onTapped: Widgets.setValue(cs.wid, "color", sw.modelData.hex) }
                    }
                }
                ChipButton {
                    icon: "plus"; text: App.strings.dr_custom; fontSize: 11; implicitHeight: 26
                    onClicked: {
                        root.colorTarget = cs.wid
                        colorDialog.selectedColor = root.accentOf(cs.wid)
                        colorDialog.open()
                    }
                }
            }
        }
    }

    // ---------- একটি উইজেটের কার্ড: বামে প্রিভিউ, ডানে সেটিং ----------
    component WidgetCard: GlassCard {
        id: wc
        property string wid: ""
        property string icon: ""
        property string title: ""
        property string desc: ""
        property int previewWidth: 300
        property int previewHeight: 150
        property alias extra: extraCol.data
        property alias preview: previewBody.data
        readonly property var c: root.cfg(wid)

        Layout.fillWidth: true
        Layout.preferredHeight: Math.max(wcRow.implicitHeight, previewHeight + 40) + padding * 2
        padding: 18
        glowColor: root.accentOf(wid)
        glowIdle: c.enabled ? 0.6 : 0.2

        RowLayout {
            id: wcRow
            anchors.fill: parent
            spacing: 20

            // প্রিভিউ (আসল উইজেটের মতোই)
            ColumnLayout {
                Layout.fillWidth: false
                Layout.alignment: Qt.AlignTop
                spacing: 8
                Rectangle {
                    Layout.preferredWidth: wc.previewWidth
                    Layout.preferredHeight: wc.previewHeight
                    radius: Theme.radius
                    color: Theme.alpha(Theme.background, wc.c.opacity !== undefined ? wc.c.opacity : 0.75)
                    border.width: 1
                    border.color: Theme.alpha(root.accentOf(wc.wid), 0.7)
                    Item {
                        id: previewBody
                        anchors.fill: parent
                        anchors.margins: 14
                    }
                }
                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: App.strings.wg_preview
                    color: Theme.textMuted
                    font.pixelSize: 11
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignTop
                spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 12
                    IconBadge { icon: wc.icon; size: 40; colorA: root.accentOf(wc.wid); colorB: Theme.accent2 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Text { text: wc.title; color: Theme.text; font.pixelSize: 16; font.weight: Font.Bold }
                        Text {
                            Layout.fillWidth: true
                            text: wc.desc
                            color: Theme.textMuted
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                        }
                    }
                    Text {
                        text: wc.c.enabled ? App.strings.wg_shown : App.strings.wg_hidden
                        color: wc.c.enabled ? Theme.green : Theme.textMuted
                        font.pixelSize: 12
                        font.weight: Font.Bold
                    }
                    GlassSwitch {
                        checked: wc.c.enabled === true
                        onToggled: (v) => Widgets.setEnabled(wc.wid, v)
                    }
                }
                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }
                ColumnLayout {
                    id: extraCol
                    Layout.fillWidth: true
                    spacing: 10
                }
                CommonSettings { wid: wc.wid }
            }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Text { text: App.strings.nav_widgets; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
            Text {
                Layout.fillWidth: true
                text: App.strings.wg_subtitle
                color: Theme.textMuted
                font.pixelSize: 13
                elide: Text.ElideRight
            }
        }

        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: width
            contentHeight: cards.implicitHeight + 8
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            ColumnLayout {
                id: cards
                width: parent.width - 8
                spacing: 14

                // ---- কীভাবে ব্যবহার করবেন ----
                GlassCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: helpRow.implicitHeight + padding * 2
                    padding: 14
                    glow: false
                    RowLayout {
                        id: helpRow
                        width: parent.width
                        spacing: 12
                        SvgIcon { Layout.alignment: Qt.AlignTop; name: "info"; size: 20; color: Theme.accentText }
                        Text {
                            Layout.fillWidth: true
                            text: App.strings.wg_help
                            color: Theme.textMuted
                            font.pixelSize: 12
                            wrapMode: Text.WordWrap
                            lineHeight: 1.15
                        }
                    }
                }

                // ---- ঘড়ি ----
                WidgetCard {
                    wid: "clock"
                    icon: "clock"
                    title: App.strings.wg_clock
                    desc: App.strings.wg_clock_desc
                    previewWidth: 300; previewHeight: 140
                    preview: ClockFace {
                        anchors.fill: parent
                        options: root.cfg("clock").options || ({})
                        accent: root.accentOf("clock")
                        live: root.visible
                    }
                    extra: [
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            ChipButton {
                                fontSize: 12; implicitHeight: 30; icon: "clock"
                                text: App.strings.wg_24h
                                active: (root.cfg("clock").options || {}).hour24 === true
                                onClicked: Widgets.setOption("clock", "hour24", !((root.cfg("clock").options || {}).hour24 === true))
                            }
                            ChipButton {
                                fontSize: 12; implicitHeight: 30; icon: "timer"
                                text: App.strings.wg_seconds
                                active: (root.cfg("clock").options || {}).showSeconds === true
                                onClicked: Widgets.setOption("clock", "showSeconds", !((root.cfg("clock").options || {}).showSeconds === true))
                            }
                            ChipButton {
                                fontSize: 12; implicitHeight: 30; icon: "grid"
                                text: App.strings.wg_date
                                active: (root.cfg("clock").options || {}).showDate !== false
                                onClicked: Widgets.setOption("clock", "showDate", (root.cfg("clock").options || {}).showDate === false)
                            }
                        }
                    ]
                }

                // ---- সিস্টেম মনিটর ----
                WidgetCard {
                    wid: "system"
                    icon: "activity"
                    title: App.strings.wg_system
                    desc: App.strings.wg_system_desc
                    previewWidth: 300; previewHeight: 230
                    preview: SystemFace {
                        anchors.fill: parent
                        options: root.cfg("system").options || ({})
                        accent: root.accentOf("system")
                    }
                    extra: [
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            Repeater {
                                model: [
                                    { key: "cpu", label: App.strings.sys_cpu, icon: "cpu" },
                                    { key: "ram", label: App.strings.sys_ram, icon: "ram" },
                                    { key: "disk", label: App.strings.sys_disk, icon: "disk" },
                                    { key: "battery", label: App.strings.sys_battery, icon: "battery" },
                                    { key: "network", label: App.strings.sys_network, icon: "wifi" }
                                ]
                                delegate: ChipButton {
                                    required property var modelData
                                    fontSize: 12; implicitHeight: 30
                                    icon: modelData.icon
                                    text: modelData.label
                                    active: (root.cfg("system").options || {})[modelData.key] !== false
                                    onClicked: Widgets.setOption("system", modelData.key, !active)
                                }
                            }
                        }
                    ]
                }

                // ---- শর্টকাট ----
                WidgetCard {
                    wid: "shortcuts"
                    icon: "grid"
                    title: App.strings.wg_shortcuts
                    desc: App.strings.wg_shortcuts_desc.arg(Widgets.maxShortcuts)
                    previewWidth: 300; previewHeight: 200
                    preview: ShortcutsFace {
                        anchors.fill: parent
                        accent: root.accentOf("shortcuts")
                    }
                    extra: [
                        Text {
                            visible: Widgets.presets.length > 0
                            text: App.strings.sc_add_popular
                            color: Theme.textMuted
                            font.pixelSize: 12
                        },
                        Flow {
                            Layout.fillWidth: true
                            visible: Widgets.presets.length > 0
                            spacing: 6
                            Repeater {
                                model: Widgets.presets
                                delegate: ChipButton {
                                    required property var modelData
                                    fontSize: 12; implicitHeight: 30; icon: "plus"
                                    text: modelData.name
                                    onClicked: Widgets.addPreset(modelData.key)
                                }
                            }
                        },
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            ChipButton {
                                fontSize: 12; implicitHeight: 30; icon: "upload"
                                text: App.strings.sc_add_file
                                onClicked: fileDialog.open()
                            }
                            ChipButton {
                                fontSize: 12; implicitHeight: 30; icon: "folder"
                                text: App.strings.sc_add_folder
                                onClicked: folderDialog.open()
                            }
                        },
                        Text {
                            visible: Widgets.shortcuts.length > 0
                            text: App.strings.sc_current.arg(Widgets.shortcuts.length).arg(Widgets.maxShortcuts)
                            color: Theme.textMuted
                            font.pixelSize: 12
                        },
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: Widgets.shortcuts
                                delegate: ChipButton {
                                    required property var modelData
                                    fontSize: 12; implicitHeight: 30; icon: "close"
                                    text: modelData.name
                                    dimmed: !modelData.exists
                                    onClicked: Widgets.removeShortcut(modelData.id)
                                }
                            }
                        }
                    ]
                }
            }
        }
    }

    ColorDialog {
        id: colorDialog
        onAccepted: Widgets.setValue(root.colorTarget, "color", selectedColor.toString())
    }
    FileDialog {
        id: fileDialog
        title: App.strings.sc_dialog_file
        fileMode: FileDialog.OpenFile
        nameFilters: [App.strings.sc_filter_programs + " (*.exe *.lnk *.bat *.cmd)", App.strings.sc_filter_all + " (*)"]
        onAccepted: Widgets.addCustom(selectedFile)
    }
    FolderDialog {
        id: folderDialog
        title: App.strings.sc_dialog_folder
        onAccepted: Widgets.addCustom(selectedFolder)
    }
}
