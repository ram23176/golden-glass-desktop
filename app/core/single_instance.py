"""অ্যাপ একবারই চলবে (Single Instance)।

দ্বিতীয়বার চালু করলে (বা Explorer মেনু থেকে) নতুন উইন্ডো না খুলে আগের চালু
অ্যাপকে বার্তা পাঠানো হয় — যেমন "show" বা "folder:<পাথ>"।
নাম ডেটা ফোল্ডার অনুযায়ী, তাই টেস্টের অ্যাপ আসল অ্যাপের সঙ্গে গুলিয়ে যায় না।
"""

import getpass
import hashlib

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from app.core.paths import USER_DATA_DIR


def server_name() -> str:
    # resolve(): একই ফোল্ডারের ছোট (যেমন USERNA~1) ও পূর্ণ নাম যেন একই সার্ভার নাম দেয়
    try:
        folder = str(USER_DATA_DIR.resolve())
    except OSError:
        folder = str(USER_DATA_DIR)
    tag = hashlib.sha1(folder.lower().encode()).hexdigest()[:10]
    return f"GoldenGlassDesktop-{getpass.getuser()}-{tag}"


def send_to_running(message: str, timeout_ms: int = 600) -> bool:
    """চালু অ্যাপ থাকলে বার্তা পাঠিয়ে True; না থাকলে False।"""
    socket = QLocalSocket()
    socket.connectToServer(server_name())
    if not socket.waitForConnected(timeout_ms):
        return False
    socket.write((message + "\n").encode("utf-8"))
    socket.flush()
    socket.waitForBytesWritten(timeout_ms)
    socket.disconnectFromServer()
    # ফাংশন শেষ হলে socket মুছে যায় — তার আগে বার্তা পুরোপুরি পৌঁছানো নিশ্চিত করা
    if socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
        socket.waitForDisconnected(timeout_ms)
    return True


class InstanceServer(QObject):
    messageReceived = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_connection)

    def start(self) -> bool:
        QLocalServer.removeServer(server_name())   # আগের ক্র্যাশের অবশিষ্ট নাম পরিষ্কার
        return self._server.listen(server_name())

    def _on_connection(self) -> None:
        # বার্তা খুব ছোট এবং পাঠানোর সঙ্গে সঙ্গে সংযোগ বন্ধ হয়ে যায়,
        # তাই সংযোগ আসামাত্র (সর্বোচ্চ ১ সেকেন্ড অপেক্ষা করে) পুরোটা পড়ে নেওয়া হয়
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            data = b""
            while not data.endswith(b"\n"):
                if not sock.bytesAvailable() and not sock.waitForReadyRead(1000):
                    break
                data += bytes(sock.readAll().data())
            sock.disconnectFromServer()
            sock.deleteLater()
            for line in data.decode("utf-8", errors="replace").splitlines():
                if line.strip():
                    self.messageReceived.emit(line.strip())
