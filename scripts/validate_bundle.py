"""তৈরি হওয়া bundle (dist\\GoldenGlass\\_internal) যাচাই — EXE না চালিয়েই।

কেন? Smart App Control চালু থাকলে স্বাক্ষরবিহীন GoldenGlass.exe চলতে দেয় না।
তাই স্বাক্ষরিত Python দিয়ে, কিন্তু **শুধু bundle-এর ভেতরের** ui/, assets/ ও QML module
ব্যবহার করে অ্যাপ চালানো হয়, সব পেজ, ভাষা, থিম ও উইজেট খুলে দেখা হয় কোনো QML Error আসে কি না।
ধরা পড়ে: ছাঁকনিতে দরকারি QML module বাদ পড়া, ফাইল ভুল জায়গায় যাওয়া।
ধরা পড়ে না: PyInstaller-এর নিজস্ব EXE লঞ্চারের সমস্যা (সেটি Smart App Control বন্ধ এমন PC-তে দেখতে হবে)।

চালানো:  .\\.venv\\Scripts\\python.exe scripts\\validate_bundle.py
"""

import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist" / "GoldenGlass" / "_internal"
QML_DIR = BUNDLE / "PySide6" / "qml"


def main() -> int:
    if not (BUNDLE / "ui" / "qml" / "Main.qml").is_file():
        print("✗ bundle পাওয়া যায়নি — আগে build করুন")
        return 1
    os.environ["GOLDENGLASS_DATA_DIR"] = tempfile.mkdtemp(prefix="gg_bundle_")
    sys.frozen = True                      # অ্যাপ নিজেকে EXE ভাববে → ui/assets bundle থেকে নেবে
    sys._MEIPASS = str(BUNDLE)
    sys.path.insert(0, str(ROOT))

    from PySide6.QtCore import QCoreApplication, QtMsgType, qInstallMessageHandler
    from PySide6.QtQml import QQmlApplicationEngine

    import main
    from app.core import paths
    assert paths.RESOURCE_DIR == BUNDLE, paths.RESOURCE_DIR

    class BundleOnlyEngine(QQmlApplicationEngine):
        """শুধু bundle-এর QML module দেখতে পায় (venv-এর পুরো Qt নয়)।"""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # plugin path ছোঁয়া হয় না — ডিফল্ট "." মানে প্রতিটি qmldir-এর নিজের ফোল্ডার
            self.setImportPathList([str(QML_DIR), "qrc:/qt-project.org/imports", "qrc:/qt/qml"])

    main.QQmlApplicationEngine = BundleOnlyEngine

    problems = []

    def handler(mode, _ctx, msg):
        if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            problems.append(msg)

    qInstallMessageHandler(handler)
    g = main.GoldenGlassApp([sys.argv[0]])
    if not g.ok():
        print("✗ bundle থেকে UI লোড হয়নি:\n" + "\n".join(problems[:15]))
        return 1

    def pump(ms):
        end = time.time() + ms / 1000
        while time.time() < end:
            QCoreApplication.processEvents()
            time.sleep(0.005)

    win = g.engine.rootObjects()[0]
    for lang in ("bn", "en"):
        g.app_controller.setLanguage(lang)
        for theme in ("golden_glass", "light_glass"):
            g.themes.applyTheme(theme)
            for i in range(10):
                win.setProperty("currentIndex", i)
                pump(120)
    for wid in ("clock", "system", "shortcuts"):
        g.widgets.setEnabled(wid, True)
    pump(500)
    for wid in ("clock", "system", "shortcuts"):
        g.widgets.setEnabled(wid, False)
    g.app_controller.exitApp()
    pump(200)

    if problems:
        print("✗ bundle-এ QML সমস্যা:\n" + "\n".join(problems[:20]))
        return 1
    print(f"✓ bundle ঠিক আছে — সব ১০টি পেজ × ২ ভাষা × ২ থিম ও ৩টি উইজেট, শুধু bundle-এর QML ({QML_DIR.name}) দিয়ে")
    return 0


if __name__ == "__main__":
    sys.exit(main())
