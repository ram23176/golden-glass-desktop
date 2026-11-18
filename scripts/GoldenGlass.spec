# -*- mode: python ; coding: utf-8 -*-
# PyInstaller-এর নির্দেশনা — Golden Glass Desktop কে GoldenGlass.exe বানায়।
# সরাসরি নয়, scripts\build.ps1 এটি চালায়:  python -m PyInstaller scripts\GoldenGlass.spec
#
# ফল: dist\GoldenGlass\GoldenGlass.exe  (+ _internal ফোল্ডার)
# "onedir" ধরন: দ্রুত চালু হয় এবং Antivirus-এর ভুল সতর্কতা কম আসে; Installer পুরো ফোল্ডারটি বসায়।

import os
from pathlib import Path

ROOT = Path(SPECPATH).parent
SLIM = os.environ.get("GG_SLIM", "1") == "1"      # অপ্রয়োজনীয় Qt অংশ বাদ (GG_SLIM=0 দিলে সব রাখে)

# ---- অ্যাপের যে QML module লাগে (বাকি সব বাদ) ----
KEEP_QML_TOP = {"QtQml", "QtQuick", "QtCore"}
KEEP_QTQUICK = {"Controls", "Layouts", "Effects", "Dialogs", "Templates", "Window", "Shapes", "tooling"}
KEEP_CONTROLS = {"Basic", "impl"}

# ---- যে Qt DLL / plugin লাগে না (QML module বাদ দিলেও PyInstaller এগুলো আগেই ধরে ফেলে) ----
DROP_DLL_WORDS = (
    "3D", "Quick3D", "Charts", "DataVisualization", "Graphs", "WebEngine", "WebChannel", "WebSockets",
    "WebView", "Positioning", "Location", "Multimedia", "Sensors", "TextToSpeech", "RemoteObjects",
    "Scxml", "StateMachine", "Test", "Pdf", "VirtualKeyboard", "SpatialAudio", "Bluetooth", "Nfc",
    "SerialPort", "SerialBus", "Designer", "Help", "Sql", "QuickParticles", "QuickTimeline", "Scene2D",
    "ShaderTools", "LabsAnimation", "LabsFolderListModel", "LabsQmlModels", "LabsSettings", "LabsSharedImage",
    "LabsWavefrontMesh", "LabsPlatform", "LabsSynchronizer", "Lottie", "Grpc", "Protobuf", "HttpServer",
    "NetworkAuth", "Concurrent", "UiTools", "QuickControls2Fusion", "QuickControls2Imagine",
    "QuickControls2Material", "QuickControls2Universal", "QuickControls2FluentWinUI3",
    "QuickControls2Windows", "QuickControls2MacOS", "QuickControls2IOS", "QuickVectorImage", "Svg2",
)
DROP_PLUGIN_DIRS = {"sqldrivers", "multimedia", "position", "sensors", "webview", "texttospeech",
                    "geoservices", "qmltooling", "designer", "canbus", "renderers", "sceneparsers",
                    "assetimporters", "geometryloaders", "renderplugins", "qmllint", "help"}


def keep(dest: str) -> bool:
    parts = Path(dest).parts
    if len(parts) < 2 or parts[0] != "PySide6":
        return True
    name = parts[-1]
    if parts[1] == "qml":
        if len(parts) < 3:
            return True
        top = parts[2]
        if top not in KEEP_QML_TOP:
            return False
        if top == "QtQuick" and len(parts) > 4:            # QtQuick/<sub>/…
            sub = parts[3]
            if sub not in KEEP_QTQUICK:
                return False
            if sub == "Controls" and len(parts) > 5 and parts[4] not in KEEP_CONTROLS:
                return False
        return True
    if parts[1] == "plugins" and len(parts) > 2 and parts[2] in DROP_PLUGIN_DIRS:
        return False
    if parts[1] == "translations":        # Qt-এর নিজস্ব অনুবাদ — অ্যাপ নিজের i18n ব্যবহার করে
        return False
    if name.lower().endswith((".dll", ".pyd")) and name.startswith(("Qt6", "Qt")):
        stem = name.split(".")[0]
        if any(stem == f"Qt6{w}" or stem.startswith(f"Qt6{w}") or stem == f"Qt{w}" for w in DROP_DLL_WORDS):
            return False
    if name.lower() in ("qt6webenginecore.dll", "qtwebengineprocess.exe"):
        return False
    return True


a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "ui"), "ui"), (str(ROOT / "assets"), "assets")],
    hiddenimports=["PySide6.QtSvg", "PySide6.QtNetwork", "PySide6.QtQuickControls2", "psutil"],
    excludes=["tkinter", "unittest", "pytest", "coverage", "pyflakes", "pydoc", "PyInstaller",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
              "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtMultimedia", "PySide6.QtPdf"],
    noarchive=False,
)

if SLIM:
    before = len(a.datas) + len(a.binaries)
    a.datas = [d for d in a.datas if keep(d[0])]
    a.binaries = [b for b in a.binaries if keep(b[0])]
    print(f"[GoldenGlass] বাদ দেওয়া ফাইল: {before - len(a.datas) - len(a.binaries)}")

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="GoldenGlass",
    icon=str(ROOT / "assets" / "images" / "logo.ico"),
    version=str(ROOT / "scripts" / "version_info.txt"),
    console=False,              # উইন্ডো অ্যাপ — কালো কনসোল খুলবে না
    disable_windowed_traceback=False,
    upx=False,                  # UPX সংকোচন Antivirus-এর ভুল সতর্কতা বাড়ায় — বন্ধ
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    upx=False,
    name="GoldenGlass",
)
