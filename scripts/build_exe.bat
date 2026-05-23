@echo off
setlocal

set PROJECT_ROOT=%~dp0..
set BACKEND_DIR=%PROJECT_ROOT%\backend
set FRONTEND_DIR=%PROJECT_ROOT%\frontend

echo ========================================
echo  AI Code Review - Build EXE
echo ========================================

echo.
echo [1/3] Building frontend...
cd /d "%FRONTEND_DIR%"
call npm run build
if errorlevel 1 (
    echo ERROR: Frontend build failed!
    pause
    exit /b 1
)
echo Frontend built successfully.

echo.
echo [2/3] Installing PyInstaller...
cd /d "%BACKEND_DIR%"
pip install pyinstaller --quiet
if errorlevel 1 (
    echo ERROR: PyInstaller install failed!
    pause
    exit /b 1
)

echo.
echo [3/3] Building EXE with PyInstaller...
cd /d "%BACKEND_DIR%"
pyinstaller ai-code-review.spec --clean --noconfirm
if errorlevel 1 (
    echo ERROR: PyInstaller build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Build complete!
echo  Output: %BACKEND_DIR%\dist\ai-code-review\
echo ========================================
echo.
echo Before running the EXE, copy these to the output directory:
echo   - backend\.env  (configuration file)
echo.
pause
