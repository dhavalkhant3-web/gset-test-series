@echo off
REM GSET Workbench V1.10 - DRY RUN of the complete autonomous processing.
REM Works on a temporary COPY of backend\data; nothing in backend\data is changed.
REM Optional: put the folder of your official PDFs after PDFS= to include them in the trial.
cd /d "%~dp0"
set "PDFS="
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
if "%PDFS%"=="" (
  ".venv\Scripts\python.exe" gset_run.py --data data --subject ALL --dry-run
) else (
  ".venv\Scripts\python.exe" gset_run.py --data data --pdfs "%PDFS%" --subject ALL --dry-run
)
echo.
echo DRY RUN finished. backend\data was NOT changed. See the report folder named above.
pause
