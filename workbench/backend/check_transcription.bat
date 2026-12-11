@echo off
REM GSET Workbench - check an outside transcription (files_23.zip) against the official keys and papers in data\.
REM Nothing in data\ is changed. Result: transcription_check\ (send TRANSCRIPTION_CHECK.md and the two JSON files).
cd /d "%~dp0"
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
set "ZIPF="
set /p "ZIPF=Full path of the zip (for example G:\GSET\files_23.zip), then Enter: "
if not exist "%ZIPF%" (
  echo File not found: "%ZIPF%"
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gset_check_transcription.py --data data --input "%ZIPF%" --out transcription_check
echo.
echo Done. Send the 3 files in %cd%\transcription_check
pause
