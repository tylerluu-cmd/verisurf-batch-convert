@echo off
echo Verisurf Batch CATIA-to-STEP Converter (TEST: response-based waiting)
echo =====================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Install Python from python.org or Microsoft Store.
    echo Make sure "Add Python to PATH" is checked during install.
    pause
    exit /b 1
)

if "%~1"=="" (
    echo No folder dragged. Using default folder from script config.
    echo.
    python "%~dp0verisurf_batch_convert_TEST.py"
) else (
    echo Processing folder: %~1
    echo.
    python "%~dp0verisurf_batch_convert_TEST.py" "%~1"
)

echo.
echo Script finished.
pause
