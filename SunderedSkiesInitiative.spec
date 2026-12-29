# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.hooks import collect_all

# Wörterbuch der Namenskorrektur (server/namen.py) liegt neben dem Code.
datas = [('web', 'web'), ('server/woerter-de.txt.gz', 'server')]
binaries = []
# pystray waehlt sein Windows-Backend erst zur Laufzeit - PyInstaller sieht es sonst nicht.
hiddenimports = ['qrcode', 'ifaddr', 'pystray._win32']
hiddenimports += collect_submodules('PIL')
tmp_ret = collect_all('uvicorn')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('websockets')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('httptools')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('anyio')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('zeroconf')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pydantic')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pydantic_core')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
# Spracherkennung (server/sprache.py), siehe Ordner-Spec.
for _p in ('sherpa_onnx', 'onnx_asr', 'onnxruntime', 'av', 'sounddevice', '_sounddevice_data'):
    tmp_ret = collect_all(_p)
    datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['sw_initiative.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Dev-/Test-Werkzeuge gehoeren nicht in die Spieler-.exe (haelt sie schlank).
    excludes=['pytest', '_pytest', 'pluggy', 'iniconfig', 'pygments',
              'colorama', 'tkinter'],
    noarchive=False,
    optimize=0,
)
# Entwickler-Werkzeuge aus web/static (Musterseite, Testbilder: _lab*) nicht
# ausliefern - sie liegen nur fuer die Entwicklung im Repo.
import os
a.datas = [d for d in a.datas if not os.path.basename(d[0]).startswith('_lab')]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SunderedSkiesInitiative',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    # Kein schwarzes Fenster mehr (2.0.6): Symbol neben der Uhr, siehe server/fenster.py.
    console=False,
    icon='web/static/app.ico',
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
