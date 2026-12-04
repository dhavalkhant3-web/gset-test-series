@echo off
REM GSET Workbench V1.12.2 - install test tools and run every test.
REM Tests use temporary folders only; backend\data is never touched.
cd /d "%~dp0"
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" set "PATH=%PATH%;C:\Program Files\Tesseract-OCR"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt -r requirements-dev.txt
".venv\Scripts\python.exe" -m compileall -q app.py workbench_core.py tip_generator.py gset_run.py gset_classifier.py gset_recheck.py auto_classifier.py gset_autoclassify.py ocr_engine.py syllabus_mapper.py gset_diagnose.py autonomous.py figures_math.py scan_layout.py gset_export_app.py
".venv\Scripts\python.exe" -m pytest -rs tests > test_results.txt 2>&1
type test_results.txt
echo.
echo Results saved to %cd%\test_results.txt
pause
