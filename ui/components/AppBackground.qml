// পুরো উইন্ডোর পটভূমি: বর্তমান Windows ওয়ালপেপার, ব্লার করা, উপরে কাচের আবরণ।
// Performance Mode-এ ব্লার ও রঙিন আলো বন্ধ থাকে (কম ক্ষমতার PC-এর জন্য)।
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root

    Rectangle {
        anchors.fill: parent
        color: Theme.background
    }

    // ওয়ালপেপার না পেলে (বা Performance Mode-এ) সুন্দর গ্রেডিয়েন্ট
    Rectangle {
        anchors.fill: parent
        visible: wallpaper.status !== Image.Ready || Theme.performance || !Theme.wallpaperBackground
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.bgGradA }
            GradientStop { position: 0.6; color: Theme.bgGradB }
            GradientStop { position: 1.0; color: Theme.bgGradC }
        }
    }

    Image {
        id: wallpaper
        // কিনারা ব্লারে কালো না হওয়ার জন্য উইন্ডোর চেয়ে একটু বড়
        anchors.fill: parent
        anchors.margins: -60
        source: App.wallpaperSource
        sourceSize.width: 1280          // ব্লার হবে, তাই ছোট আকারে লোড — কম RAM
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: false
        visible: !Theme.performance && Theme.wallpaperBackground   // ব্লার ছাড়া ছবি পেছনে থাকলে লেখা পড়তে কষ্ট হয়
        layer.enabled: visible && status === Image.Ready
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 2)), Math.max(1, Math.round(height / 2)))   // ঝাপসা গ্লো — অর্ধেক মাপে যথেষ্ট, মেমরি ¼
        layer.effect: MultiEffect {
            blurEnabled: Theme.blur > 0
            blur: 1.0
            blurMax: Math.max(1, Theme.blur)
            saturation: 0.15
        }
    }

    // কাচের আবরণ (লেখা পড়া সহজ করে)
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.overlayTop }
            GradientStop { position: 1.0; color: Theme.overlayBottom }
        }
    }

    // উষ্ণ সোনালি ও বেগুনি আলো
    Rectangle {
        visible: !Theme.performance
        width: parent.width * 0.55
        height: width
        radius: width / 2
        x: -width * 0.25
        y: parent.height - height * 0.55
        color: Theme.accent2
        opacity: Theme.dark ? 0.16 : 0.12
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 4)), Math.max(1, Math.round(height / 4)))   // বড় ঝাপসা আলো — ¼ মাপে যথেষ্ট
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 64 }
    }
    Rectangle {
        visible: !Theme.performance
        width: parent.width * 0.45
        height: width
        radius: width / 2
        x: parent.width - width * 0.7
        y: -height * 0.35
        color: Theme.accent
        opacity: Theme.dark ? 0.14 : 0.08
        layer.enabled: visible
        layer.textureSize: Qt.size(Math.max(1, Math.round(width / 4)), Math.max(1, Math.round(height / 4)))   // বড় ঝাপসা আলো — ¼ মাপে যথেষ্ট
        layer.effect: MultiEffect { blurEnabled: true; blur: 1.0; blurMax: 64 }
    }
}
