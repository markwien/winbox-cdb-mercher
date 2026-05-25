# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
import sys


ROOT = Path(SPECPATH).parents[1]
ENTRYPOINT = ROOT / "src" / "winbox_cdb_merger" / "__main__.py"

excluded_modules = [
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DRender",
    "PySide6.QtBluetooth",
    "PySide6.QtCharts",
    "PySide6.QtConcurrent",
    "PySide6.QtDataVisualization",
    "PySide6.QtDesigner",
    "PySide6.QtGraphs",
    "PySide6.QtHelp",
    "PySide6.QtHttpServer",
    "PySide6.QtLocation",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtNetworkAuth",
    "PySide6.QtNfc",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtPositioning",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickWidgets",
    "PySide6.QtRemoteObjects",
    "PySide6.QtScxml",
    "PySide6.QtSensors",
    "PySide6.QtSerialBus",
    "PySide6.QtSerialPort",
    "PySide6.QtSpatialAudio",
    "PySide6.QtSql",
    "PySide6.QtStateMachine",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "PySide6.QtTextToSpeech",
    "PySide6.QtUiTools",
    "PySide6.QtWebChannel",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebSockets",
    "PySide6.QtXml",
]


excluded_binary_fragments = [
    "PySide6/Qt6Network",
    "PySide6/Qt6Pdf",
    "PySide6/Qt6Qml",
    "PySide6/Qt6QmlModels",
    "PySide6/Qt6Quick",
    "PySide6/Qt6VirtualKeyboard",
    "PySide6/QtNetwork.pyd",
    "PySide6/opengl32sw",
    "PySide6/plugins/imageformats/",
    "PySide6/plugins/platforms/qdirect2d",
    "PySide6/plugins/tls/",
    "PySide6/translations/",
    "libcrypto-3",
    "libssl-3",
]


def _without_excluded_fragments(toc):
    kept = []
    for entry in toc:
        normalized_name = entry[0].replace("\\", "/")
        if any(fragment in normalized_name for fragment in excluded_binary_fragments):
            continue
        kept.append(entry)
    return kept


a = Analysis(
    [str(ENTRYPOINT)],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluded_modules,
    noarchive=False,
    optimize=2,
)

a.binaries = _without_excluded_fragments(a.binaries)
a.datas = _without_excluded_fragments(a.datas)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="winbox-cdb-merger",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="winbox-cdb-merger",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="winbox-cdb-merger.app",
        icon=None,
        bundle_identifier="com.markwien.winbox-cdb-merger",
    )
