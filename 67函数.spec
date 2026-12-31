# -*- mode: python ; coding: utf-8 -*-
"""67函数 Aurora 的单文件打包配置。

在项目目录运行： python -m PyInstaller --noconfirm --clean 67函数.spec
需要 Python 3.12、PySide6-Essentials 与同名版本的 shiboken6。
"""

from pathlib import Path

ROOT = Path(SPECPATH)

a = Analysis(
    [str(ROOT / 'run_67.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / 'assets'), 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Qt 版已经不再使用 Tkinter；排除旧工具链，减小体积并避免无用依赖。
    excludes=['tkinter', '_tkinter', 'turtle', 'unittest', 'pydoc_data'],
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
    name='67函数',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    # 解压到启动时的工作目录（从资源管理器双击即为 exe 所在目录并自动清理）。
    # 这样可绕开部分 Windows 环境中继承的 TEMP 对单文件解压不友好的问题。
    runtime_tmpdir='.',
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=str(ROOT / 'packaging' / 'version_info.txt'),
    icon=[str(ROOT / 'assets' / 'icon.ico')],
)
