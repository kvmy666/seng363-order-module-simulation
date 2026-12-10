@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set "PYEXE="

py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 set "PYEXE=py -3"

if not defined PYEXE (
  python -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python"
)

if not defined PYEXE (
  if exist "C:\Program Files\Python313\python.exe" set PYEXE="C:\Program Files\Python313\python.exe"
)

if not defined PYEXE (
  echo ERROR: Python 3 was not found.
  echo Install Python 3 or run the pipeline with the full path:
  echo   "C:\Program Files\Python313\python.exe" code\run_experiments.py
  pause
  exit /b 1
)

echo Using interpreter: %PYEXE%
echo Running the full simulation study...
%PYEXE% code\run_experiments.py
if errorlevel 1 (
  echo.
  echo ERROR: the simulation pipeline failed. See the messages above.
  pause
  exit /b 1
)

if exist "report\build_report.py" (
  echo.
  echo Building the report...
  %PYEXE% report\build_report.py
  if errorlevel 1 echo WARNING: report builder failed. Simulation results are still valid.
)

echo.
echo Results: %CD%\results
echo Figures: %CD%\figures
echo Metadata: %CD%\results\run_metadata.txt
echo.
pause
endlocal
