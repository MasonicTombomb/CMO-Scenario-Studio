# PyInstaller spec for CMO Scenario Studio (one-folder Windows build).
# Use packaging/build_release.py rather than running this directly; it also writes version_info.txt.
# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

HERE = Path(SPECPATH)
ROOT = HERE.parent
SRC = ROOT / "src"
PKG = SRC / "cmo_studio"

datas = [
    (str(PKG / "export" / "lua" / "*.lua"), "cmo_studio/export/lua"),
    (str(PKG / "resources" / "*"), "cmo_studio/resources"),
    (str(PKG / "data" / "*.json"), "cmo_studio/data"),
]

# Qt modules the studio never imports; leaving them out keeps the download small.
excludes = [
    "tkinter", "unittest", "pydoc", "pytest",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebChannel",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.Qt3DCore", "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets", "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtPositioning", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtSql", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtRemoteObjects", "PySide6.QtSpatialAudio",
    "PySide6.QtTextToSpeech", "PySide6.QtWebSockets", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
]

a = Analysis(
    [str(HERE / "entry.py")],
    pathex=[str(SRC)],
    datas=datas,
    hiddenimports=["PySide6.QtSvg"],
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CMO-Scenario-Studio",
    icon=str(HERE / "icon.ico"),
    version=str(HERE / "version_info.txt"),
    console=False,
    upx=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="CMO-Scenario-Studio",
    upx=False,
)
