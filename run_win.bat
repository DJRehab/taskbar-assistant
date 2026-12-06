@echo off
rem Starts Taskbar Assistant from source (Windows). First run: creates .venv-win and installs.
cd /d "%~dp0"
if not exist .venv-win\Scripts\pythonw.exe (
  py -3.13 -m venv .venv-win || python -m venv .venv-win
  .venv-win\Scripts\python -m pip install --disable-pip-version-check -r requirements.txt
)
start "" .venv-win\Scripts\pythonw.exe assistant.py
echo Taskbar Assistant running. Quit from the tray icon (right click).
