@echo off
REM GSET Workbench - ONE CLICK: process a folder of official PDFs (any subjects) and export app-ready JSON.
REM 1) asks for the PDF folder   2) processes it into backend\data (backup first)
REM 3) writes the app files to backend\app_export\assets\subjects\<subject>\  (your app repository is NOT touched)
cd /d "%~dp0"
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
set "PDFS="
set /p "PDFS=Folder with the official PDFs (question papers + final keys + syllabus), then Enter: "
if "%PDFS%"=="" (
  echo No folder given.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gset_run.py --data data --pdfs "%PDFS%" --subject ALL --allow-production-data
".venv\Scripts\python.exe" gset_export_app.py --data data --out app_export
echo.
echo App files: %cd%\app_export\assets\subjects\   (report: app_export\EXPORT_REPORT.md)
echo To copy them into your app repository automatically, run export_to_app.bat
pause
