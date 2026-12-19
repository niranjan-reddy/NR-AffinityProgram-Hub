# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

root = Path(SPECPATH).parent

# Add other application-specific resources and dynamically imported modules here.
datas = [(str(root / 'static'), 'static'), (str(root / 'packaging' / 'webview2'), 'webview2')]
hiddenimports = []

a = Analysis(
    [str(root / 'app.py')],
    pathex=[str(root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(root / 'packaging' / 'webview2-hook.py')],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Flightfolio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(root / 'packaging' / 'flightfolio.ico'),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='Flightfolio')