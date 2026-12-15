@echo off
echo Installing PyInstaller...
pip install pyinstaller
pyinstaller --onefile --noconsole --name CS2-Toolkit cs2_overlay.py
echo.
echo Done. Your program: dist\CS2-Toolkit.exe
pause
