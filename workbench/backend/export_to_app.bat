@echo off
REM GSET Workbench - copy the verified questions into your app repository (gset-test-series).
REM Sessions the repository already has are kept unchanged and not exported again.
REM Replaced files are backed up first to <repository>\_workbench_backup_<time>\ . Commit yourself afterwards.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv not found in %cd%
  pause
  exit /b 1
)
set "REPO="
set /p "REPO=Folder of your app repository (the folder that contains pubspec.yaml), then Enter: "
if not exist "%REPO%\pubspec.yaml" (
  echo pubspec.yaml not found in "%REPO%"
  pause
  exit /b 1
)
".venv\Scripts\python.exe" gset_export_app.py --data data --out app_export --repo "%REPO%" --apply
echo.
echo Done. Open GitHub Desktop, check the changes, then Commit and Push.
pause
