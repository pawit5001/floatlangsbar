@echo off
REM ─────────────────────────────────────────────────────────────────────────
REM  Build floating_lang_bar.exe with PyInstaller
REM  Run this script once to produce dist\floating_lang_bar.exe
REM ─────────────────────────────────────────────────────────────────────────

echo [1/3] Checking PyInstaller...
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo      PyInstaller not found – installing...
    pip install pyinstaller
)

echo [2/3] Building executable...
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "FloatingLangBar" ^
    --icon app_icon.ico ^
    --add-data "app_icon.ico;." ^
    floating_lang_bar.py

echo [3/3] Done!
echo.
echo  Output: dist\FloatingLangBar.exe
echo  Double-click it to run – no Python installation needed.
echo.
pause
