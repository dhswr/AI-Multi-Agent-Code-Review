# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path

block_cipher = None
backend_dir = os.path.dirname(os.path.abspath(SPEC))
project_dir = os.path.dirname(backend_dir)
frontend_dist = os.path.join(project_dir, "frontend", "dist")

a = Analysis(
    [os.path.join(backend_dir, "run.py")],
    pathex=[backend_dir],
    binaries=[],
    datas=[
        (frontend_dist, "frontend_dist"),
        (os.path.join(backend_dir, "alembic"), "alembic"),
    ],
    hiddenimports=[
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "aiosqlite",
        "sqlalchemy",
        "sqlalchemy.dialects.sqlite",
        "chromadb",
        "chromadb.api",
        "chromadb.config",
        "numpy",
        "anthropic",
        "httpx",
        "pydantic",
        "pydantic_settings",
        "email.mime.text",
        "email.mime.multipart",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "pandas",
        "scipy",
        "PIL",
        "cv2",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ai-code-review",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ai-code-review",
)
