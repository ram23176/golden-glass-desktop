"""Single Instance: চালু অ্যাপ অন্য প্রোগ্রাম (দ্বিতীয় কপি / Explorer মেনু) থেকে বার্তা পায় কি না।"""

import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication

from app.core import single_instance
from app.core.single_instance import InstanceServer, send_to_running

ROOT = Path(__file__).resolve().parents[1]

# আলাদা প্রক্রিয়া (process) থেকে বার্তা পাঠানো — বাস্তবে ঠিক এভাবেই হয়
SENDER = """
import sys
sys.path.insert(0, sys.argv[1])
from PySide6.QtCore import QCoreApplication
app = QCoreApplication([])
from app.core import single_instance as si
si.server_name = lambda: sys.argv[2]
print(si.send_to_running(sys.argv[3]))
"""


@pytest.fixture
def name(monkeypatch):
    # অন্য টেস্টে চালু অ্যাপের সঙ্গে নাম যেন না মেলে
    n = f"GoldenGlassTest-{uuid.uuid4().hex}"
    monkeypatch.setattr(single_instance, "server_name", lambda: n)
    return n


def test_message_from_another_process(qapp, name):
    received = []
    server = InstanceServer()
    assert server.start()
    server.messageReceived.connect(received.append)

    message = "folder:C:\\Users\\Test\\আমার ফোল্ডার"
    proc = subprocess.Popen(
        [sys.executable, "-c", SENDER, str(ROOT), name, message],
        stdout=subprocess.PIPE, encoding="utf-8",
    )
    end = time.time() + 10
    while (proc.poll() is None or not received) and time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.01)
    assert proc.stdout.read().strip() == "True"
    assert received == [message]
    server._server.close()


def test_no_running_instance(qapp, name):
    # কোনো অ্যাপ চালু নেই → False (তখন নতুন অ্যাপ চালু হবে)
    assert send_to_running("show", timeout_ms=200) is False
