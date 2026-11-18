"""UI টেস্ট: পুরো অ্যাপ চালু করে সব পেজ, ভাষা, মোড, থিম ও পারফরম্যান্স মোডের প্রতিটি
সমন্বয়ে QML কোনো Error/Warning দেয় কি না।"""

import time

import pytest
from PySide6.QtCore import QCoreApplication, QtMsgType, qInstallMessageHandler

PAGES = 10


@pytest.fixture(scope="module")
def app_instance():
    messages = []

    def handler(mode, _ctx, msg):
        if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
            messages.append(msg)

    qInstallMessageHandler(handler)
    import main
    g = main.GoldenGlassApp(["test"])
    yield g, messages
    qInstallMessageHandler(None)


def pump(ms: int) -> None:
    end = time.time() + ms / 1000
    while time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.005)


def test_main_window_loads_without_qml_errors(app_instance):
    g, messages = app_instance
    assert g.ok(), "Main.qml লোড হয়নি"
    roots = g.engine.rootObjects()
    assert len(roots) == 2, "মূল উইন্ডো ও উইজেট — দুটি root object থাকার কথা"
    win = roots[0]
    for i in range(PAGES):
        win.setProperty("currentIndex", i)
        pump(150)
    assert messages == [], "QML warning/error:\n" + "\n".join(messages)


def test_every_combination_has_no_warnings(app_instance):
    """২ ভাষা × ২ মোড × ৭ থিম × পারফরম্যান্স মোড — প্রতিটিতে সব পেজ।"""
    g, messages = app_instance
    win = g.engine.rootObjects()[0]
    app, themes = g.app_controller, g.themes
    theme_ids = [t["id"] for t in themes.themes]
    try:
        for lang in ("bn", "en"):
            app.setLanguage(lang)
            for perf in (False, True):
                app.setProperty("performanceMode", perf)
                for dark in (True, False):
                    app.setProperty("darkMode", dark)
                    for tid in theme_ids:
                        themes.previewTheme(tid)
                        pump(20)
                    themes.cancelPreview()
                    for i in range(PAGES):
                        win.setProperty("currentIndex", i)
                        pump(40)
    finally:
        app.setLanguage("bn")
        app.setProperty("performanceMode", False)
        app.setProperty("darkMode", True)
        win.setProperty("currentIndex", 0)
    assert messages == [], "QML warning/error:\n" + "\n".join(messages[:20])


def test_widgets_and_editor_states(app_instance):
    """উইজেট চালু/বন্ধ, থিম এডিটর ও প্রিভিউ বার — কোনো warning নয়।"""
    g, messages = app_instance
    for wid in ("clock", "system", "shortcuts"):
        g.widgets.setEnabled(wid, True)
    pump(400)
    g.themes.startCustom("ocean_blue")
    g.themes.setDraftColor("accent", "#FF0000")
    pump(200)
    g.themes.cancelDraft()
    for wid in ("clock", "system", "shortcuts"):
        g.widgets.setEnabled(wid, False)
    pump(200)
    assert messages == [], "QML warning/error:\n" + "\n".join(messages[:20])
    QCoreApplication.instance().quit()
