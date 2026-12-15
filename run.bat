@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "VENV_PY=.venv\Scripts\python.exe"
if not exist "%VENV_PY%" goto setup
"%VENV_PY%" -c "import tkinter, playwright.sync_api" >nul 2>nul
if errorlevel 1 goto setup
goto run

:setup
echo Run setup.ps1 in PowerShell to install the dependencies first.
pause
exit /b 1

:run
"%VENV_PY%" "%~dp0messenger_tool.py"
if errorlevel 1 (
    echo The application stopped. Review the error above.
    pause
    exit /b 1
)
exit /b 0
