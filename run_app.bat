@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found: .venv\Scripts\python.exe
    echo Please create the virtual environment and install dependencies first.
    echo.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "main.py"
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo [ERROR] SongCi Reader exited with code %EXIT_CODE%.
    echo.
    pause
)

exit /b %EXIT_CODE%
