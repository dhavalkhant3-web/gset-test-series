@echo off
REM GSET Workbench V1.12 - start the local server (AUTONOMOUS mode; set GSET_AUTONOMOUS=0 for review mode)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%. Create it first: py -m venv .venv
  pause
  exit /b 1
)
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
echo Open http://127.0.0.1:8000/review  -  upload PDFs there, or copy them into %cd%\data\inbox (processed automatically)
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
