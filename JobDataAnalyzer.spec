# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'pandas',
        'customtkinter', 
        'scipy',
        'scipy.stats',
        'scipy.stats._stats',
        'scipy.special',
        'scipy.integrate',
        'numpy',
        'matplotlib',
        'matplotlib.backends.backend_tkagg',
        'matplotlib.backends.backend_agg',
        'matplotlib.figure',
        'matplotlib.pyplot',
        'seaborn',
        'PIL',
        'PIL._tkinter_finder',
        'PIL.Image',
        'PIL.ImageTk',
        'openpyxl',
        'openpyxl.chart',
        'tkinter',
        'tkinter.filedialog',
        'threading',
        'datetime',
        'os',
        'sys',
        'json',
        'warnings',
        'traceback',
        'importlib'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

datas = []
for pkg in ['matplotlib', 'seaborn', 'pandas', 'customtkinter']:
    datas.extend(collect_data_files(pkg))

a.datas += datas

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='JobDataAnalyzer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # Сжатие для уменьшения размера
    console=False,  # Без консоли (оконное приложение)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
    onefile=True  # Важно: создаем один файл!
)