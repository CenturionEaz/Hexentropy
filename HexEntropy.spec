# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\Users\\praty\\OneDrive\\Desktop\\Hexentropy\\hexentropy\\__main__.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['pygame', 'numpy', 'hexentropy', 'hexentropy.hexgrid', 'hexentropy.world', 'hexentropy.entropy', 'hexentropy.entities', 'hexentropy.ai', 'hexentropy.abilities', 'hexentropy.weather', 'hexentropy.render', 'hexentropy.audio', 'hexentropy.ui', 'hexentropy.replay', 'hexentropy.save', 'hexentropy.daily_seed', 'hexentropy.widget_mode', 'hexentropy.game', 'hexentropy.accounts', 'hexentropy.guidebook'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='HexEntropy',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
