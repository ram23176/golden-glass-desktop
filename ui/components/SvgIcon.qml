// যেকোনো রঙের SVG আইকন।  ব্যবহার:  SvgIcon { name: "home"; color: Theme.gold; size: 20 }
// ছবিটি Python-এর IconImageProvider (image://icon/...) থেকে আসে।
import QtQuick
import "../themes"

Image {
    id: root
    property string name: ""
    property color color: Theme.text
    property int size: 20

    width: size
    height: size
    sourceSize: Qt.size(size * 2, size * 2)   // HiDPI স্ক্রিনেও ঝকঝকে
    fillMode: Image.PreserveAspectFit
    smooth: true
    mipmap: true
    source: name.length > 0 ? "image://icon/" + name + "/" + String(color).substring(1) : ""
}
