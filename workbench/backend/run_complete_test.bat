@echo off
REM GSET Workbench V1.12 - RUN COMPLETE GSET PROCESSING (all subjects) on the ISOLATED TEST database.
REM Source PDFs are only read. The production backend\data folder is refused by gset_run.py.
cd /d "%~dp0"
set "TEST_DATA="
for /d %%D in ("%~dp0backend\data_migration_test_*") do set "TEST_DATA=%%~fD"
if not defined TEST_DATA if exist "G:\GSET\v19_update\backend\backend\data_migration_test_20261126" set "TEST_DATA=G:\GSET\v19_update\backend\backend\data_migration_test_20261126"
if not defined TEST_DATA set "TEST_DATA=%~dp0data_test"
set "PDFS=G:\GSET\New folder (3)\04 life science"
if not exist "%PDFS%" set /p "PDFS=Folder with the official PDFs (paste the path, then Enter): "
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
echo Test database folder: %TEST_DATA%
echo PDF folder: %PDFS%
".venv\Scripts\python.exe" gset_run.py --data "%TEST_DATA%" --pdfs "%PDFS%" --subject ALL
echo.
echo Exit code %ERRORLEVEL%  (0 = COMPLETED, 2 = INCOMPLETE with blockers listed above, 1 = FAILED)
pause
