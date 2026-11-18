// Frameless উইন্ডোর কিনারা টেনে আকার পরিবর্তনের অদৃশ্য হ্যান্ডেল।
// Windows-এর নিজস্ব resize ব্যবহার করে (startSystemResize), তাই মসৃণ ও Snap সমর্থিত।
import QtQuick

Item {
    id: root
    required property var window
    property int grip: 6

    anchors.fill: parent
    visible: root.window.visibility === Window.Windowed
    z: 1000

    component Edge: MouseArea {
        property int edges: 0
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        onPressed: root.window.startSystemResize(edges)
    }

    Edge { edges: Qt.LeftEdge;   cursorShape: Qt.SizeHorCursor; x: 0; y: root.grip; width: root.grip; height: root.height - root.grip * 2 }
    Edge { edges: Qt.RightEdge;  cursorShape: Qt.SizeHorCursor; x: root.width - root.grip; y: root.grip; width: root.grip; height: root.height - root.grip * 2 }
    Edge { edges: Qt.TopEdge;    cursorShape: Qt.SizeVerCursor; x: root.grip; y: 0; width: root.width - root.grip * 2; height: root.grip }
    Edge { edges: Qt.BottomEdge; cursorShape: Qt.SizeVerCursor; x: root.grip; y: root.height - root.grip; width: root.width - root.grip * 2; height: root.grip }

    Edge { edges: Qt.LeftEdge | Qt.TopEdge;     cursorShape: Qt.SizeFDiagCursor; x: 0; y: 0; width: root.grip * 2; height: root.grip * 2 }
    Edge { edges: Qt.RightEdge | Qt.BottomEdge; cursorShape: Qt.SizeFDiagCursor; x: root.width - root.grip * 2; y: root.height - root.grip * 2; width: root.grip * 2; height: root.grip * 2 }
    Edge { edges: Qt.RightEdge | Qt.TopEdge;    cursorShape: Qt.SizeBDiagCursor; x: root.width - root.grip * 2; y: 0; width: root.grip * 2; height: root.grip * 2 }
    Edge { edges: Qt.LeftEdge | Qt.BottomEdge;  cursorShape: Qt.SizeBDiagCursor; x: 0; y: root.height - root.grip * 2; width: root.grip * 2; height: root.grip * 2 }
}
