# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [
    ('ezReport/assets/ezReport.ico', 'ezReport/assets'),
]
binaries = []
hiddenimports = [
    'ezReport.core.sap2000_export_worker',
    'ezReport.core.sap2000_interface',
    'ezReport.core.sap2000_exporter',
    'ezReport.core.sap2000_csv_parser',
    'ezReport.core.sap2000_group_extractor',
    'ezReport.core.mathcad_interface',
    'ezReport.core.logging_config',
    'ezReport.models.data_types',
    'ezReport.models.mathcad_variables',
    'ezReport.models.mathcad_variable_manager',
    'ezReport.models.project_info',
    'ezReport.ui.group_selector',
    'ezReport.ui.load_case_selector',
    'ezReport.ui.data_viewer_tab',
    'ezReport.ui.target_selector',
    'win32com',
    'win32com.client',
    'comtypes',
    'comtypes.client',
    'comtypes.gen',
    'MathcadPy',
    'pythoncom',
    'pywintypes',
    'json',
    'csv',
    'sqlite3',
    'threading',
    'queue',
]

# Collect PySide6 with all its Qt plugins and DLLs
tmp_ret = collect_all('PySide6')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['comtypes.test', 'win32com.test'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    exclude_binaries=False,
    name='ezReport',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch='x86_64',
    codesign_identity=None,
    entitlements_file=None,
    icon='ezReport/assets/ezReport.ico',
    version='version_info.txt',
)