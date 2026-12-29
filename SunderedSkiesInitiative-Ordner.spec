# -*- mode: python ; coding: utf-8 -*-
# Ordner-Variante ("onedir") fuer verwaltete/Firmen-Laptops.
#
# Die normale Einzeldatei-.exe entpackt sich bei JEDEM Start nach %TEMP% und
# fuehrt sich von dort aus. Genau das verbieten AppLocker/WDAC-Richtlinien und
# viele Endpoint-Schutz-Programme - der Doppelklick tut dann scheinbar nichts.
# Diese Variante laeuft komplett aus ihrem eigenen Ordner, ohne Temp-Umweg,
# und startet nebenbei deutlich schneller.
from PyInstaller.utils.hooks import collect_submodules, collect_all

# Wörterbuch der Namenskorrektur (server/namen.py) liegt neben dem Code.
datas = [('web', 'web'), ('server/woerter-de.txt.gz', 'server')]
binaries = []
# pystray waehlt sein Windows-Backend erst zur Laufzeit - PyInstaller sieht es sonst nicht.
hiddenimports = ['qrcode', 'ifaddr', 'pystray._win32']
hiddenimports += collect_submodules('PIL')
# sherpa_onnx/av: Spracherkennung für die Spielabend-Aufnahme (server/sprache.py),
# bringt onnxruntime und ffmpeg mit (~55 MB im Zip). Die Modelle sind NICHT
# dabei, die lädt der SL einmalig nach data/modelle.
for paket in ('uvicorn', 'websockets', 'httptools', 'anyio', 'zeroconf',
              'pydantic', 'pydantic_core', 'sherpa_onnx', 'onnx_asr', 'onnxruntime', 'av', 'sounddevice', '_sounddevice_data'):
    d, b, h = collect_all(paket)
    datas += d; binaries += b; hiddenimports += h

a = Analysis(
    ['sw_initiative.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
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
    [],
    exclude_binaries=True,
    name='SunderedSkiesInitiative',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    # Kein schwarzes Fenster mehr (2.0.6): Symbol neben der Uhr, siehe server/fenster.py.
    console=False,
    icon='web/static/app.ico',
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
    upx=False,
    upx_exclude=[],
    name='SunderedSkies-Ordnerversion',
)
