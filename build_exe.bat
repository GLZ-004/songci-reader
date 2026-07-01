@echo off
setlocal
cd /d "%~dp0"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name SongCi --add-data "app\assets\style.qss;app\assets" --add-data "app\data\source.txt;app\data" main.py
if errorlevel 1 exit /b 1
if not exist "dist\SongCi\app\assets" mkdir "dist\SongCi\app\assets"
if not exist "dist\SongCi\app\data" mkdir "dist\SongCi\app\data"
copy /Y "app\assets\style.qss" "dist\SongCi\app\assets\style.qss" >nul
copy /Y "app\data\source.txt" "dist\SongCi\app\data\source.txt" >nul
.venv\Scripts\python.exe tools\prepare_release_db.py
if errorlevel 1 exit /b 1
endlocal

