@echo off
REM GSET Workbench - copy the verified questions into your app repository (gset-test-series).
REM Sessions from elsewhere are kept unchanged; sessions this workbench exported earlier are written again.
REM Replaced files are backed up first to gset_app_backups\ next to the repository. Commit yourself afterwards.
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
".venv\Scripts\python.exe" gset_export_app.py --data data --out app_export --repo "%REPO%" --apply --refresh
echo.
echo Done. Open GitHub Desktop, check the changes, then Commit and Push.
pause
