// সোনালি টগল সুইচ।  checked মানটি বাইরে থেকে বাঁধা থাকে; ক্লিক করলে toggled(নতুন মান)।
//   GlassSwitch { checked: App.darkMode; onToggled: (v) => App.darkMode = v }
import QtQuick
import QtQuick.Effects
import "../themes"

Item {
    id: root
    property bool checked: false
    signal toggled(bool value)

    width: 54
    height: 30

    Rectangle {
        anchors.fill: parent
        radius: height / 2
        color: Theme.track
        border.width: 1
        border.color: Theme.border
    }
    Rectangle {
        anchors.fill: parent
        radius: height / 2
        opacity: root.checked ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.animNormal } }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: Theme.buttonTop }
            GradientStop { position: 1.0; color: Theme.buttonBottom }
        }
    }

    Rectangle {
        id: knob
        width: 24
        height: 24
        radius: 12
        y: 3
        x: root.checked ? root.width - width - 3 : 3
        color: "#FFFFFF"
        Behavior on x { NumberAnimation { duration: Theme.animNormal; easing.type: Easing.OutBack } }
        layer.enabled: !Theme.performance
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: "#80000000"
            shadowBlur: 0.4
            shadowVerticalOffset: 1
        }
    }

    HoverHandler { cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: root.toggled(!root.checked) }
}
