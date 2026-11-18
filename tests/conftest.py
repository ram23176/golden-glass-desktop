"""pytest সেটআপ — প্রজেক্ট ফোল্ডারকে import path-এ যোগ করে এবং
টেস্ট চলাকালীন আসল ব্যবহারকারীর ডেটা না ছুঁয়ে আলাদা temp ফোল্ডার ব্যবহার করে।"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("GOLDENGLASS_DATA_DIR", tempfile.mkdtemp(prefix="goldenglass_test_"))


@pytest.fixture(scope="session")
def qapp():
    """ছবি পড়া/লেখা ও Qt সিগনালের জন্য একটি QApplication।"""
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(["test"])
