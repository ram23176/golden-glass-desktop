// Golden Glass Design System — সব রং, মাপ ও অ্যানিমেশনের সময় এক জায়গায়।
// যেকোনো QML ফাইলে:  import "../themes"   তারপর  Theme.accent, Theme.glass ...
//
// রংগুলো আসে Python-এর ThemeController থেকে (Main.qml-এ Binding দিয়ে p ও look সেট হয়),
// তাই থিম বা Appearance বদলালে পুরো অ্যাপ সঙ্গে সঙ্গে বদলে যায়।
pragma Singleton
import QtQuick

QtObject {
    id: theme

    property var p: ({})        // বর্তমান থিমের রং (Themes.palette)
    property var look: ({})     // Appearance (Themes.look)
    property bool animations: true
    property bool performance: false

    readonly property bool dark: p.dark !== undefined ? p.dark : true

    // ---- থিমের রং ----
    readonly property color accent: p.accent || "#FFB800"
    readonly property color accent2: p.accent2 || "#FF8C00"
    readonly property color accentLight: p.accentLight || "#FFD27A"
    readonly property color accentSoft: p.accentSoft || "#29FFB800"      // হালকা পটভূমি (নির্বাচিত টাইল)
    readonly property color accentEdge: p.accentEdge || "#E6FFE7A6"      // সক্রিয় বাটনের উজ্জ্বল কিনারা
    readonly property color glowColor: p.glow || accent
    readonly property color buttonTop: p.buttonTop || "#FFC21A"
    readonly property color buttonBottom: p.buttonBottom || "#FF8C00"
    readonly property color onAccent: p.onAccent || "#2A1A00"
    // পুরনো নাম (আগের কোড যেন না ভাঙে)
    readonly property color gold: accent
    readonly property color orange: accent2
    readonly property color textOnGold: onAccent

    // ---- পৃষ্ঠতল ----
    readonly property color background: p.background || "#14101F"
    readonly property color overlayTop: p.overlayTop || "#8C14101F"
    readonly property color overlayBottom: p.overlayBottom || "#D914101F"
    readonly property color glass: p.glass || "#99261C30"
    readonly property color glassHover: p.glassHover || "#B8332640"
    readonly property color glassStrong: p.glassStrong || "#CC1C1426"
    readonly property color glassInput: p.glassInput || "#47000000"
    readonly property color popupFill: p.popupFill || "#F51F1729"
    readonly property color sheen: p.sheen || "#12FFFFFF"
    readonly property color border: p.border || "#4DFFBF4D"
    readonly property color borderHover: p.borderHover || "#BFFFBF4D"
    readonly property color divider: p.divider || "#14FFFFFF"
    readonly property color track: p.track || "#1AFFFFFF"
    readonly property color bgGradA: p.bgGradA || "#2A1640"
    readonly property color bgGradB: p.bgGradB || "#3A1E2A"
    readonly property color bgGradC: p.bgGradC || "#5A2A10"

    // ---- লেখা ----
    readonly property color text: p.text || "#FFF7E8"
    readonly property color textMuted: p.textMuted || "#CDBBA5"
    readonly property color accentText: p.accentText || "#FFC53D"

    // ---- নির্দিষ্ট অর্থের রং (থিমে বদলায় না) ----
    readonly property color purple: "#9B5CFF"
    readonly property color blue: "#38BDF8"
    readonly property color pink: "#FF4FA3"
    readonly property color green: "#22C55E"
    readonly property color yellow: "#FACC15"
    readonly property color red: "#EF4444"
    readonly property color teal: "#14B8A6"

    // ---- Appearance ----
    readonly property int radius: look.radius !== undefined ? look.radius : 16
    readonly property int radiusSmall: Math.max(4, Math.round(radius * 0.62))
    readonly property int radiusLarge: Math.round(radius * 1.375)
    readonly property real glowLevel: performance ? 0 : (look.glow !== undefined ? look.glow : 1.0)
    readonly property int blur: look.blur !== undefined ? look.blur : 48
    readonly property bool wallpaperBackground: look.wallpaperBackground !== undefined ? look.wallpaperBackground : true
    readonly property real animSpeed: look.animSpeed !== undefined ? look.animSpeed : 1.0
    readonly property int spacing: 14

    // ---- অ্যানিমেশন (বন্ধ থাকলে 0; গতি বাড়ালে সময় কমে) ----
    readonly property int animFast: animations ? Math.round(140 / animSpeed) : 0
    readonly property int animNormal: animations ? Math.round(260 / animSpeed) : 0
    readonly property int animSlow: animations ? Math.round(600 / animSpeed) : 0

    // কোনো রঙে নির্দিষ্ট স্বচ্ছতা
    function alpha(c, a) {
        var col = Qt.lighter(c, 1.0)
        return Qt.rgba(col.r, col.g, col.b, a)
    }

    // ব্যবহার (%) অনুযায়ী রং — ফাঁকা ৫০%+ সবুজ, ২০–৪৯% হলুদ, ১০–১৯% কমলা, <১০% লাল
    function usageColor(usedPercent) {
        var free = 100 - usedPercent
        if (free >= 50) return green
        if (free >= 20) return yellow
        if (free >= 10) return "#FF8C00"
        return red
    }
}
