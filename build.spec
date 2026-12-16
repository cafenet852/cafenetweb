# build.spec - PyInstaller configuration for CafeNet File Receiver

import sys

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('resources', 'resources'),
        ('.env.example', '.'),
    ],
    hiddenimports=[
        'supabase', 'gotrue', 'realtime', 'postgrest', 'storage3',
        'PySide6.QtCore', 'PySide6.QtWidgets', 'PySide6.QtGui',
        'sqlite3', 'json', 'logging', 'asyncio', 'httpx', 'keyring',
        'pydantic', 'jwt',
    ],
    hookspath=[],
    runtime_hooks=[],
)

exe = EXE(
    a,
    name='CafeNetFileReceiver',
    icon='resources/icons/app.ico',
    uac_admin=False,
    console=False,
)

app = BUNDLE(
    exe,
    name='CafeNetFileReceiver.app',
    icon='resources/icons/app.ico',
    bundle_identifier='com.cafenet.filereceiver',
) if sys.platform == 'darwin' else None
