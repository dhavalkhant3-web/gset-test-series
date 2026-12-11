@echo off
REM GSET Workbench - one click: official PDFs -> checked questions -> app folder (every subject).
REM The PDF folder and the app folder are asked once and remembered (auto_settings.json).
REM To change them: AUTO_GSET.bat --change-folders
cd /d "%~dp0"
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gset_auto.py %*
pause
