@echo off
REM Build a single-file Windows exe for The Last Testament (2D Souls-like).
REM Requires Python 3.10+ on PATH (https://www.python.org/downloads/).
setlocal
cd /d "%~dp0"
echo Installing pygame-ce and PyInstaller...
python -m pip install --upgrade pygame-ce pyinstaller
if errorlevel 1 goto :err
echo.
echo Building dist\TheLastTestament.exe ...
pyinstaller --onefile --windowed --name "TheLastTestament" main.py
if errorlevel 1 goto :err
echo.
echo DONE: dist\TheLastTestament.exe
echo (Your save file will be created next to the exe on first play.)
pause
exit /b 0
:err
echo.
echo Build failed. Make sure Python 3.10+ is installed and on PATH, then retry.
pause
exit /b 1
