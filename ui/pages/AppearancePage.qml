// ✨ Appearance — কার্ডের স্বচ্ছতা, কোণার গোলাই, গ্লো, অ্যানিমেশনের গতি, ব্লার।
// সব থিমে একসঙ্গে প্রযোজ্য; স্লাইডার নাড়ালেই পুরো অ্যাপে সঙ্গে সঙ্গে দেখা যায় ও সংরক্ষিত হয়।
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../themes"
import "../components"

Item {
    id: root

    // এক সারি: আইকন + নাম/বিবরণ + বর্তমান মান + স্লাইডার
    component SliderRow: ColumnLayout {
        id: row
        property string key: ""
        property string icon: ""
        property string title: ""
        property string desc: ""
        property real from: 0
        property real to: 1
        property real stepSize: 0.01
        property var format: function (v) { return v }
        property color colorA: Theme.accent
        property color colorB: Theme.accent2

        Layout.fillWidth: true
        spacing: 4

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            IconBadge { icon: row.icon; size: 38; colorA: row.colorA; colorB: row.colorB }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 1
                Text { text: row.title; color: Theme.text; font.pixelSize: 14; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: row.desc
                    color: Theme.textMuted
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
            }
            Rectangle {
                width: valueText.implicitWidth + 18
                height: 26
                radius: 13
                color: Theme.accentSoft
                border.width: 1
                border.color: Theme.borderHover
                Text {
                    id: valueText
                    anchors.centerIn: parent
                    text: row.format(slider.value)
                    color: Theme.accentText
                    font.pixelSize: 12
                    font.weight: Font.Bold
                }
            }
        }
        GlassSlider {
            id: slider
            Layout.fillWidth: true
            from: row.from
            to: row.to
            stepSize: row.stepSize
            value: Themes.look[row.key]
            onMoved: Themes.setAppearance(row.key, value)
        }
        // "ডিফল্টে ফেরান" চাপলে স্লাইডারও আগের জায়গায়
        Connections {
            target: Themes
            function onLookChanged() {
                if (!slider.pressed)
                    slider.value = Themes.look[row.key]
            }
        }
    }

    component SwitchRow: RowLayout {
        id: srow
        property string icon: ""
        property string title: ""
        property string desc: ""
        property bool checked: false
        property color colorA: Theme.accent
        property color colorB: Theme.accent2
        signal toggled(bool value)
        Layout.fillWidth: true
        spacing: 12
        IconBadge { icon: srow.icon; size: 38; colorA: srow.colorA; colorB: srow.colorB }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1
            Text { text: srow.title; color: Theme.text; font.pixelSize: 14; font.weight: Font.Bold }
            Text {
                Layout.fillWidth: true
                text: srow.desc
                color: Theme.textMuted
                font.pixelSize: 11
                wrapMode: Text.WordWrap
            }
        }
        GlassSwitch { checked: srow.checked; onToggled: (v) => srow.toggled(v) }
    }

    component Divider: Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.divider }

    ColumnLayout {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { text: App.strings.nav_appearance; color: Theme.text; font.pixelSize: 26; font.weight: Font.Bold }
                Text {
                    Layout.fillWidth: true
                    text: App.strings.ap_subtitle
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
            }
            GlowButton { text: App.strings.ap_reset; icon: "refresh"; primary: false; onClicked: Themes.resetAppearance() }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // ================= নিয়ন্ত্রণ =================
            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentWidth: width
                contentHeight: controlsCard.height + 8
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                GlassCard {
                    id: controlsCard
                    width: parent.width - 8
                    height: controlsCol.implicitHeight + padding * 2
                    padding: 20

                    ColumnLayout {
                        id: controlsCol
                        width: parent.width
                        spacing: 14

                        SliderRow {
                            key: "cardOpacity"; icon: "widgets"
                            title: App.strings.ap_opacity; desc: App.strings.ap_opacity_desc
                            from: 0.30; to: 0.95; stepSize: 0.01
                            format: function (v) { return Math.round(v * 100) + "%" }
                            colorA: "#38BDF8"; colorB: "#2563EB"
                        }
                        Divider {}
                        SliderRow {
                            key: "radius"; icon: "maximize"
                            title: App.strings.ap_radius; desc: App.strings.ap_radius_desc
                            from: 6; to: 28; stepSize: 1
                            format: function (v) { return Math.round(v) + " px" }
                            colorA: "#9B5CFF"; colorB: "#6D28D9"
                        }
                        Divider {}
                        SliderRow {
                            key: "glow"; icon: "sparkle"
                            title: App.strings.ap_glow; desc: App.strings.ap_glow_desc
                            from: 0; to: 1.5; stepSize: 0.05
                            format: function (v) { return Math.round(v * 100) + "%" }
                        }
                        Divider {}
                        SwitchRow {
                            icon: "activity"
                            title: App.strings.set_animations; desc: App.strings.set_animations_desc
                            checked: App.animationsEnabled
                            colorA: "#FF4FA3"; colorB: "#DB2777"
                            onToggled: (v) => App.animationsEnabled = v
                        }
                        SliderRow {
                            visible: App.animationsEnabled
                            key: "animSpeed"; icon: "timer"
                            title: App.strings.ap_anim; desc: App.strings.ap_anim_desc
                            from: 0.5; to: 2.0; stepSize: 0.1
                            format: function (v) { return v.toFixed(1) + "×" }
                            colorA: "#FF4FA3"; colorB: "#DB2777"
                        }
                        Divider {}
                        SliderRow {
                            key: "blur"; icon: "image"
                            title: App.strings.ap_blur; desc: App.strings.ap_blur_desc
                            from: 0; to: 64; stepSize: 1
                            format: function (v) { return Math.round(v) }
                            colorA: "#22C55E"; colorB: "#15803D"
                        }
                        SwitchRow {
                            icon: "monitor"
                            title: App.strings.ap_wallpaper_bg; desc: App.strings.ap_wallpaper_bg_desc
                            checked: Themes.look.wallpaperBackground === true
                            colorA: "#22C55E"; colorB: "#15803D"
                            onToggled: (v) => Themes.setAppearance("wallpaperBackground", v)
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            visible: App.performanceMode
                            spacing: 8
                            SvgIcon { name: "info"; size: 16; color: Theme.accentText }
                            Text {
                                Layout.fillWidth: true
                                text: App.strings.ap_perf_note
                                color: Theme.accentText
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                            }
                        }
                    }
                }
            }

            // ================= লাইভ প্রিভিউ =================
            ColumnLayout {
                Layout.fillWidth: false        // Layout-এর ভেতরের Layout ডিফল্টে চওড়া হতে চায় — তাই বন্ধ
                Layout.preferredWidth: 340
                Layout.fillHeight: true
                spacing: 14

                GlassCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: prevCol.implicitHeight + padding * 2
                    padding: 18
                    hoverable: true

                    ColumnLayout {
                        id: prevCol
                        width: parent.width
                        spacing: 14
                        SectionHeader { icon: "expand"; text: App.strings.ap_preview }
                        RowLayout {
                            spacing: 12
                            IconBadge { icon: "palette"; size: 44 }
                            ColumnLayout {
                                spacing: 1
                                Text { text: App.strings.ap_sample_title; color: Theme.text; font.pixelSize: 15; font.weight: Font.Bold }
                                Text { text: App.strings.ap_sample_text; color: Theme.textMuted; font.pixelSize: 12 }
                            }
                        }
                        GlassProgressBar { Layout.fillWidth: true; value: 68; barColor: Theme.accent }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 8
                            ChipButton { text: App.strings.th_active; active: true; icon: "check" }
                            ChipButton { text: Themes.activeName; icon: "palette" }
                        }
                        RowLayout {
                            spacing: 10
                            GlowButton { text: App.strings.th_apply; icon: "check" }
                            GlowButton { text: App.strings.btn_cancel; primary: false }
                            Item { Layout.fillWidth: true }
                            GlassSwitch { checked: true }
                        }
                    }
                }

                GlassCard {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 190
                    padding: 12
                    ThemeMiniPreview { anchors.fill: parent; p: Themes.palette }
                }

                Item { Layout.fillHeight: true }
            }
        }
    }
}
