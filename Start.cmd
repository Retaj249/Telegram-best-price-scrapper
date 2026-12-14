@echo off
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\AccuUp\venv\Scripts\python.exe"
if not exist "%PY%" python -m venv "%LOCALAPPDATA%\AccuUp\venv"
"%PY%" -c "import telethon, aiohttp, win32crypt, python_socks, playwright" 2>nul || "%PY%" -m pip install -r requirements.txt
start "" "%LOCALAPPDATA%\AccuUp\venv\Scripts\pythonw.exe" "%~dp0app.py"
