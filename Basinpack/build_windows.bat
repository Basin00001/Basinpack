@echo off
setlocal
cd /d "%~dp0"

py -3.13 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

pyinstaller --noconfirm --clean --windowed --name Basinpack --onedir --collect-all PySide6 --collect-all libtorrent run_basinpack.py

if errorlevel 1 (
  echo EXE build failed.
  pause
  exit /b 1
)

echo.
echo Build complete: dist\Basinpack\Basinpack.exe
echo Install Inno Setup 6, then compile installer\Basinpack.iss to create Setup.
pause
