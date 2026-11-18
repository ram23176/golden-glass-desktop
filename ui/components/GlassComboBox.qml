// কাচের ড্রপডাউন।  model: [{ text: "...", value: ... }]
//   GlassComboBox { model: [...]; selectedValue: Wallpapers.fitMode; onPicked: (v) => Wallpapers.setFitMode(v) }
import QtQuick
import QtQuick.Controls
import "../themes"

ComboBox {
    id: root
    property var selectedValue
    signal picked(var value)

    textRole: "text"
    valueRole: "value"
    implicitHeight: 40
    font.pixelSize: 13

    function syncIndex() {
        var i = indexOfValue(selectedValue)
        if (i !== currentIndex)
            currentIndex = i
    }
    onSelectedValueChanged: syncIndex()
    onModelChanged: syncIndex()
    Component.onCompleted: syncIndex()
    onActivated: (index) => root.picked(valueAt(index))

    contentItem: Text {
        leftPadding: 14
        rightPadding: 34
        text: root.displayText
        color: Theme.text
        font.pixelSize: 13
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }

    indicator: SvgIcon {
        x: root.width - width - 12
        y: (root.height - height) / 2
        name: "chevron-down"
        size: 16
        color: Theme.accentText
        rotation: root.popup.visible ? 180 : 0
        Behavior on rotation { NumberAnimation { duration: Theme.animFast } }
    }

    background: Rectangle {
        radius: 12
        color: root.hovered ? Theme.glassHover : Theme.glassInput
        border.width: 1
        border.color: (root.hovered || root.popup.visible) ? Theme.borderHover : Theme.border
    }

    delegate: ItemDelegate {
        id: item
        required property var modelData
        required property int index
        width: ListView.view ? ListView.view.width : root.width
        height: 36
        highlighted: root.highlightedIndex === index
        contentItem: Text {
            text: item.modelData.text
            color: item.highlighted ? Theme.textOnGold : Theme.text
            font.pixelSize: 13
            font.weight: root.currentIndex === item.index ? Font.Bold : Font.Normal
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            radius: 8
            color: item.highlighted ? Theme.gold : "transparent"
        }
    }

    popup: Popup {
        y: root.height + 4
        width: root.width
        implicitHeight: Math.min(contentItem.implicitHeight + 12, 320)
        padding: 6
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: root.popup.visible ? root.delegateModel : null
            currentIndex: root.highlightedIndex
            boundsBehavior: Flickable.StopAtBounds
            ScrollIndicator.vertical: ScrollIndicator {}
        }
        background: Rectangle {
            radius: 12
            color: Theme.dark ? "#241A30" : "#FFF8EE"
            border.width: 1
            border.color: Theme.borderHover
        }
    }
}
