@echo off
REM GSET Workbench V1.12 - start the server on port 8002 against an ISOLATED TEST database.
REM The test data folder is found automatically:
REM   1) backend\backend\data_migration_test_*  (next to this file)
REM   2) G:\GSET\v19_update\backend\backend\data_migration_test_20261126  (old location)
REM   3) otherwise a new empty folder backend\data_test is used
cd /d "%~dp0"
set "TEST_DATA="
for /d %%D in ("%~dp0backend\data_migration_test_*") do set "TEST_DATA=%%~fD"
if not defined TEST_DATA if exist "G:\GSET\v19_update\backend\backend\data_migration_test_20261126" set "TEST_DATA=G:\GSET\v19_update\backend\backend\data_migration_test_20261126"
if not defined TEST_DATA set "TEST_DATA=%~dp0data_test"
set "GSET_DATA_DIR=%TEST_DATA%"
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
echo Test database folder: %GSET_DATA_DIR%
echo Open http://127.0.0.1:8002/review   (PDFs can also be copied into %GSET_DATA_DIR%\inbox)
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8002
pause
